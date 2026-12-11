"""
Normal-only patch anomaly model (PatchCore-style nearest-neighbour memory bank).

Learns ONLY from defect-free reference images of the product (no labelled defects needed).
 - Each image is cut into overlapping 32x32 patches (stride 16).
 - Each patch becomes a small hand-crafted descriptor (intensity / chroma / gradient / extrema).
 - Descriptors of the reference images form a memory bank.
 - Anomaly score of a new patch = distance to its nearest neighbour in the bank.
 - The decision threshold `tau` is calibrated on HELD-OUT defect-free images, so
   score / tau < 1 means "within the range seen on good fabric".

This is the same idea as PatchCore (Roth et al., CVPR 2022) but with hand-crafted descriptors instead
of a pretrained CNN backbone, so it trains in seconds on a laptop with no downloads. A CNN-feature
version can replace `patch_features` without changing the rest of the pipeline.
"""
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from sklearn.neighbors import NearestNeighbors

logger = logging.getLogger(__name__)

PATCH = 32
STRIDE = 16
MODEL_TAG = "nominal-patch-knn-v1"


def _feature_maps(bgr: np.ndarray) -> np.ndarray:
    """Per-pixel-window statistics, returned as (H, W, 10) float32 maps."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    gx = np.abs(cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3))
    gy = np.abs(cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3))
    k = (PATCH, PATCH)
    kern = np.ones(k, np.uint8)

    def mean(x):
        return cv2.boxFilter(x, -1, k, normalize=True, borderType=cv2.BORDER_REFLECT)

    def std(x):
        m = mean(x)
        return np.sqrt(np.maximum(mean(x * x) - m * m, 0))

    return np.stack([
        mean(L), std(L), mean(A), mean(B), std(A), std(B),
        mean(gx), mean(gy), cv2.erode(L, kern), cv2.dilate(L, kern),
    ], axis=-1)


_LOC = [0, 2, 3, 8, 9]          # location-type features (L mean, a, b, min L, max L): subtract image median
_SCALE = [1, 4, 5, 6, 7]        # scale-type features (std, gradients): log-ratio to image median
# Minimum feature spread (noise floor). Location features are in LAB units, scale features in log units.
FLOOR = np.array([1.0, 0.10, 1.0, 1.0, 0.10, 0.10, 0.10, 0.10, 1.0, 1.0], np.float32)


def patch_features(bgr: np.ndarray) -> Tuple[np.ndarray, Tuple[int, int]]:
    """Return (N, 10) illumination-normalised descriptors for the patch grid and its shape (gh, gw).

    Each descriptor is expressed relative to the MEDIAN patch of the same image, so a global change in
    lighting or exposure does not look like a defect; only local deviation from the image's own typical
    fabric does. (Trade-off: a defect covering most of the frame cannot be detected by this model.)
    """
    maps = _feature_maps(bgr)
    h, w = maps.shape[:2]
    ys = np.arange(PATCH // 2, h - PATCH // 2 + 1, STRIDE)
    xs = np.arange(PATCH // 2, w - PATCH // 2 + 1, STRIDE)
    f = maps[np.ix_(ys, xs)].reshape(-1, maps.shape[-1]).astype(np.float32)
    f[:, _LOC] -= np.median(f[:, _LOC], axis=0)
    f[:, _SCALE] = np.log1p(f[:, _SCALE]) - np.median(np.log1p(f[:, _SCALE]), axis=0)
    return f, (len(ys), len(xs))


class NominalFabricModel:
    def __init__(self):
        self.bank: Optional[np.ndarray] = None
        self.mu: Optional[np.ndarray] = None
        self.sd: Optional[np.ndarray] = None
        self.tau: float = 1.0
        self.meta: Dict = {}
        self._nn: Optional[NearestNeighbors] = None

    # ── training ────────────────────────────────────────────────────────────
    def fit(self, images: List[np.ndarray], source: str, calib_fraction: float = 0.25,
            bank_size: int = 6000, margin: float = 1.15, seed: int = 0,
            calib_images: Optional[List[np.ndarray]] = None) -> "NominalFabricModel":
        """`images`: preprocessed (512x512 BGR) DEFECT-FREE images.

        `calib_images`: optional separate defect-free images used only to calibrate the threshold
        (pass images from different source photos than `images` to avoid optimistic calibration).
        """
        rng = np.random.RandomState(seed)
        if calib_images is not None:
            fit_imgs, cal_imgs = list(images), list(calib_images)
            n_cal = len(cal_imgs)
            if len(fit_imgs) < 8 or n_cal < 3:
                raise ValueError("Need >= 8 fit images and >= 3 calibration images")
        else:
            if len(images) < 8:
                raise ValueError("Need at least 8 defect-free reference images")
            idx = rng.permutation(len(images))
            n_cal = max(3, int(len(images) * calib_fraction))
            cal_imgs = [images[i] for i in idx[:n_cal]]
            fit_imgs = [images[i] for i in idx[n_cal:]]

        feats = np.concatenate([patch_features(im)[0] for im in fit_imgs])
        self.mu = feats.mean(0)
        self.sd = np.maximum(feats.std(0), FLOOR)   # floor: ignore sensor-level noise
        z = (feats - self.mu) / self.sd
        if len(z) > bank_size:                                    # random subsample keeps lookup fast
            z = z[rng.choice(len(z), bank_size, replace=False)]
        self.bank = z.astype(np.float32)
        self._nn = NearestNeighbors(n_neighbors=1).fit(self.bank)

        # Calibrate on held-out good images: worst patch score seen on good fabric.
        worst = [self.patch_scores(im)[0].max() for im in cal_imgs]
        self.tau = float(max(worst) * margin)
        self.meta = {
            "tag": MODEL_TAG, "trained_on": source,
            "n_reference_images": len(images), "n_bank_patches": int(len(self.bank)),
            "n_calibration_images": n_cal, "tau": self.tau,
            "calibration_worst_scores": [round(float(w), 4) for w in worst],
        }
        return self

    # ── inference ───────────────────────────────────────────────────────────
    def patch_scores(self, bgr: np.ndarray) -> Tuple[np.ndarray, Tuple[int, int]]:
        feats, shape = patch_features(bgr)
        z = ((feats - self.mu) / self.sd).astype(np.float32)
        dist, _ = self._nn.kneighbors(z)
        return dist[:, 0], shape

    def score_map(self, bgr: np.ndarray) -> Tuple[np.ndarray, float]:
        """Return (pixel map in units of tau, image ratio r = worst patch / tau)."""
        s, (gh, gw) = self.patch_scores(bgr)
        grid = (s / self.tau).reshape(gh, gw).astype(np.float32)
        pix = cv2.resize(grid, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_CUBIC)
        return pix, float(grid.max())

    # ── persistence ─────────────────────────────────────────────────────────
    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, bank=self.bank, mu=self.mu, sd=self.sd, tau=self.tau,
                            meta=json.dumps(self.meta))

    @classmethod
    def load(cls, path: Path) -> "NominalFabricModel":
        d = np.load(path, allow_pickle=False)
        m = cls()
        m.bank, m.mu, m.sd, m.tau = d["bank"], d["mu"], d["sd"], float(d["tau"])
        m.meta = json.loads(str(d["meta"]))
        m._nn = NearestNeighbors(n_neighbors=1).fit(m.bank)
        return m
