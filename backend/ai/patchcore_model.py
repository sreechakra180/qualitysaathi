"""
PatchCore (Roth et al., CVPR 2022) for fabric: normal-only anomaly detection on pretrained CNN features.

 - Backbone: ImageNet WideResNet-50-2 (torchvision), layer2 + layer3 features, frozen.
 - Local-neighbourhood aggregation (3x3 average pooling), layer3 upsampled to layer2 resolution, concatenated and
   reduced to FEAT_DIM channels.
 - Memory bank: patch features of DEFECT-FREE reference images, thinned by greedy k-centre coreset sampling.
 - Score of a patch = L2 distance to its nearest neighbour in the bank; image score = worst patch.
 - Threshold `tau` is calibrated on separate held-out defect-free images (margin x worst good score).

Same interface as ai.nominal_model.NominalFabricModel: fit / score_map / save / load / .tau / .meta.
Pretrained weights are loaded from a LOCAL file with torch.load(weights_only=True); nothing is fetched at runtime.
"""
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn.functional as F
import torchvision

logger = logging.getLogger(__name__)

MODEL_TAG = "patchcore-wrn50-v1"
FEAT_DIM = 512
INPUT_SIZE = 256
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


def _load_backbone(weights_path: Path) -> torchvision.models.ResNet:
    net = torchvision.models.wide_resnet50_2(weights=None)
    state = torch.load(str(weights_path), map_location="cpu", weights_only=True)
    # Only conv1..layer3 are used (layer2+layer3 features). A trimmed file without layer4/fc is accepted.
    missing, unexpected = net.load_state_dict(state, strict=False)
    bad = [k for k in missing if not (k.startswith("layer4") or k.startswith("fc"))]
    if bad or unexpected:
        raise RuntimeError(f"Backbone weights do not match (missing {bad[:3]}, unexpected {unexpected[:3]})")
    return net.eval()


def greedy_coreset(x: torch.Tensor, n: int, proj_dim: int = 64, seed: int = 0) -> torch.Tensor:
    """Greedy k-centre selection in a random low-dimensional projection; returns selected rows of x."""
    if n >= len(x):
        return x
    g = torch.Generator().manual_seed(seed)
    proj = torch.randn(x.shape[1], proj_dim, generator=g) / proj_dim ** 0.5
    z = x @ proj
    sel = [int(torch.randint(len(x), (1,), generator=g))]
    mind = ((z - z[sel[0]]) ** 2).sum(1)
    for _ in range(n - 1):
        i = int(mind.argmax())
        sel.append(i)
        mind = torch.minimum(mind, ((z - z[i]) ** 2).sum(1))
    return x[torch.tensor(sel)]


class PatchCoreModel:
    def __init__(self, weights_path: Optional[Path] = None):
        self.weights_path = Path(weights_path) if weights_path else None
        self.net = None
        self.bank: Optional[torch.Tensor] = None
        self.tau: float = 1.0
        self.meta: Dict = {}

    # ── features ────────────────────────────────────────────────────────────
    def _ensure_net(self):
        if self.net is None:
            if not self.weights_path or not self.weights_path.exists():
                raise FileNotFoundError(f"Backbone weights not found: {self.weights_path}")
            self.net = _load_backbone(self.weights_path)

    @torch.no_grad()
    def _features(self, bgr_images: List[np.ndarray]) -> torch.Tensor:
        """-> (B, h*w, FEAT_DIM) patch features, with grid h=w=INPUT_SIZE/8."""
        self._ensure_net()
        batch = []
        for im in bgr_images:
            rgb = cv2.cvtColor(cv2.resize(im, (INPUT_SIZE, INPUT_SIZE), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
            batch.append(torch.from_numpy(rgb).permute(2, 0, 1).float() / 255.0)
        x = (torch.stack(batch) - MEAN) / STD
        n = self.net
        x = n.maxpool(n.relu(n.bn1(n.conv1(x))))
        x = n.layer1(x)
        f2 = n.layer2(x)
        f3 = n.layer3(f2)
        f2 = F.avg_pool2d(f2, 3, 1, 1)
        f3 = F.interpolate(F.avg_pool2d(f3, 3, 1, 1), size=f2.shape[-2:], mode="bilinear", align_corners=False)
        f = torch.cat([f2, f3], dim=1)                                   # (B, 1536, h, w)
        B, C, h, w = f.shape
        f = f.permute(0, 2, 3, 1).reshape(B * h * w, C)
        f = F.adaptive_avg_pool1d(f.unsqueeze(1), FEAT_DIM).squeeze(1)    # channel reduction
        return f.reshape(B, h * w, FEAT_DIM)

    def _batched_features(self, imgs: List[np.ndarray], bs: int = 16) -> torch.Tensor:
        return torch.cat([self._features(imgs[i:i + bs]) for i in range(0, len(imgs), bs)])

    # ── training ────────────────────────────────────────────────────────────
    def fit(self, images: List[np.ndarray], source: str, calib_images: List[np.ndarray],
            bank_size: int = 6000, margin: float = 1.0, **_) -> "PatchCoreModel":
        if len(images) < 8 or len(calib_images) < 3:
            raise ValueError("Need >= 8 fit images and >= 3 calibration images (all defect-free)")
        feats = self._batched_features(images).reshape(-1, FEAT_DIM)
        self.bank = greedy_coreset(feats, bank_size)
        del feats
        worst = [float(self._patch_scores(self._features([im]))[0].max()) for im in calib_images]
        worst_blur = [float(self._blurred_map(self._patch_scores(self._features([im]))[0]).max()) for im in calib_images]
        self.tau = float(max(worst_blur) * margin)
        self.meta = {
            "tag": MODEL_TAG, "trained_on": source, "backbone": "wide_resnet50_2 (ImageNet, torchvision)",
            "n_reference_images": len(images), "n_bank_patches": int(len(self.bank)),
            "n_calibration_images": len(calib_images), "tau": self.tau,
            "calibration_worst_scores": [round(w, 4) for w in worst_blur],
        }
        return self

    # ── inference ───────────────────────────────────────────────────────────
    @torch.no_grad()
    def _patch_scores(self, feats: torch.Tensor) -> torch.Tensor:
        """feats (B, P, D) -> (B, h, w) nearest-neighbour distance to the memory bank."""
        B, P, _ = feats.shape
        d = torch.cdist(feats.reshape(B * P, -1), self.bank).min(dim=1).values
        side = int(P ** 0.5)
        return d.reshape(B, side, side)

    @staticmethod
    def _blurred_map(score_grid: torch.Tensor) -> np.ndarray:
        m = cv2.resize(score_grid.numpy(), (INPUT_SIZE, INPUT_SIZE), interpolation=cv2.INTER_LINEAR)
        return cv2.GaussianBlur(m, (0, 0), 4)

    def score_map(self, bgr: np.ndarray) -> Tuple[np.ndarray, float]:
        """(map in units of tau at the image's own size, ratio = worst point / tau)."""
        grid = self._patch_scores(self._features([bgr]))[0]
        m = self._blurred_map(grid) / self.tau
        ratio = float(m.max())
        return cv2.resize(m, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_LINEAR), ratio

    # ── persistence ─────────────────────────────────────────────────────────
    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, bank=self.bank.numpy().astype(np.float16), tau=self.tau, meta=json.dumps(self.meta))

    @classmethod
    def load(cls, path: Path, weights_path: Path) -> "PatchCoreModel":
        d = np.load(path, allow_pickle=False)
        m = cls(weights_path)
        m.bank = torch.from_numpy(d["bank"].astype(np.float32))
        m.tau = float(d["tau"])
        m.meta = json.loads(str(d["meta"]))
        return m
