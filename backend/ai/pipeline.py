"""
QualitySaathi AI — Computer Vision Pipeline & Synthetic Sample Generator
- OpenCV Preprocessing: Lanczos4 resize, CLAHE lighting normalisation, NL-Means denoising
- Image Quality Gate: Laplacian blur check + brightness bounds
- Normal-only anomaly model (ai/nominal_model.py): nearest-neighbour memory bank of patch features learned from
  DEFECT-FREE reference images, threshold calibrated on held-out good images (PatchCore-style, hand-crafted features)
- Localisation Engine: Contours, bounding boxes, severity classification
- Synthetic Textile Fabric Generator: Instant realistic cotton fabric textures with or without defects
"""
import cv2
import numpy as np
import os
import uuid
import random
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any
import logging
from ai.nominal_model import NominalFabricModel, MODEL_TAG
from core.config import settings

logger = logging.getLogger(__name__)



@dataclass
class QualityGateResult:
    passed: bool
    blur_score: float
    brightness_score: float
    rejection_reason: Optional[str] = None


@dataclass
class DefectRegion:
    x: int
    y: int
    w: int
    h: int
    label: str
    confidence: float
    anomaly_score: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "x": self.x,
            "y": self.y,
            "w": self.w,
            "h": self.h,
            "label": self.label,
            "confidence": round(self.confidence, 3),
            "anomaly_score": round(self.anomaly_score, 3)
        }


@dataclass
class InspectionResult:
    quality_gate: QualityGateResult
    triage: str  # PASS / REVIEW / REJECT
    anomaly_score: float
    defect_regions: List[DefectRegion] = field(default_factory=list)
    image_filename: Optional[str] = None
    heatmap_filename: Optional[str] = None
    bbox_filename: Optional[str] = None
    model_used: str = "unknown"
    defect_breakdown: Dict[str, int] = field(default_factory=dict)


class ImageQualityGate:
    """Pre-screening gate: Blocks blurred or badly lit frames before AI runs."""
    BLUR_THRESHOLD = 70.0        # Below is blurred (Laplacian variance)
    BRIGHTNESS_MIN = 30.0        # Below is too dark
    BRIGHTNESS_MAX = 246.0       # Above is overexposed specular glare

    def check(self, image: np.ndarray) -> QualityGateResult:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        brightness_score = float(np.mean(gray))

        passed = True
        reason = None

        if blur_score < self.BLUR_THRESHOLD:
            passed = False
            reason = f"Image too blurry (sharpness score {blur_score:.1f} < {self.BLUR_THRESHOLD:.1f}). Please steady camera."
        elif brightness_score < self.BRIGHTNESS_MIN:
            passed = False
            reason = f"Underexposed lighting (brightness {brightness_score:.1f} < {self.BRIGHTNESS_MIN:.1f}). Improve illumination."
        elif brightness_score > self.BRIGHTNESS_MAX:
            passed = False
            reason = f"Overexposed glare (brightness {brightness_score:.1f} > {self.BRIGHTNESS_MAX:.1f}). Avoid direct reflections."

        return QualityGateResult(
            passed=passed,
            blur_score=round(blur_score, 2),
            brightness_score=round(brightness_score, 2),
            rejection_reason=reason
        )


class OpenCVPreprocessor:
    """Standard industrial preprocessing."""
    TARGET_SIZE = (512, 512)

    def preprocess(self, image: np.ndarray) -> np.ndarray:
        img = cv2.resize(image, self.TARGET_SIZE, interpolation=cv2.INTER_LANCZOS4)
        # Light normalisation via CLAHE on L channel
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
        l = clahe.apply(l)
        lab = cv2.merge([l, a, b])
        return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


class NominalAnomalyEngine:
    """
    Scores a preprocessed 512x512 image against the nominal (defect-free) model.
    Map values are in units of the calibrated threshold tau: > 1 means "outside what good fabric looks like".
    """

    MIN_REGION_AREA = 150

    def __init__(self, model: NominalFabricModel):
        self.model = model

    def compute_anomaly(self, image: np.ndarray) -> Tuple[float, np.ndarray, List[DefectRegion]]:
        ratio_map, ratio = self.model.score_map(image)
        # global_score in [0,1]: tau -> 1/3 (PASS limit), 2*tau -> 2/3 (REJECT limit)
        global_score = float(min(1.0, ratio / 3.0))
        heatmap = np.clip(ratio_map / 3.0, 0.0, 1.0)
        return global_score, heatmap, self._extract_regions(ratio_map, image)

    def _extract_regions(self, ratio_map: np.ndarray, image: np.ndarray) -> List[DefectRegion]:
        binary = (ratio_map > 1.0).astype(np.uint8) * 255
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
        med_L = float(np.median(lab[..., 0]))
        med_ab = np.array([np.median(lab[..., 1]), np.median(lab[..., 2])])

        regions: List[DefectRegion] = []
        for cnt in contours:
            if cv2.contourArea(cnt) < self.MIN_REGION_AREA:
                continue
            comp = np.zeros(ratio_map.shape, np.uint8)
            cv2.drawContours(comp, [cnt], -1, 255, -1)
            peak = float(ratio_map[comp > 0].max())
            # Tighten to the region's strongest core: smooth heatmaps spread well beyond the defect itself.
            core = (comp > 0) & (ratio_map > max(1.0, 0.6 * peak))
            ys, xs = np.nonzero(core)
            if len(xs) == 0:
                continue
            x, y, w, h = int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)

            # Suggested type from simple core statistics; the supervisor confirms the real type.
            L = lab[..., 0][core]
            very_dark = float(np.mean(L < 0.4 * med_L))
            darker_by = med_L - float(L.mean())
            chroma_shift = float(np.linalg.norm(
                np.array([lab[..., 1][core].mean(), lab[..., 2][core].mean()]) - med_ab))
            aspect = max(w, h) / (min(w, h) + 1e-4)
            if very_dark > 0.15 and aspect < 2.5:
                label = "hole"
            elif aspect > 2.5 and darker_by > 3:
                label = "broken_thread"
            elif darker_by > 15 or chroma_shift > 6:
                label = "stain"
            else:
                label = "weave_anomaly"

            regions.append(DefectRegion(
                x=x, y=y, w=w, h=h, label=label,
                confidence=float(min(0.99, peak / 3.0)),      # anomaly strength, not a calibrated probability
                anomaly_score=float(peak),
            ))
        return sorted(regions, key=lambda r: r.confidence, reverse=True)


class Visualizer:
    """Renders thermal heatmaps and bounding-box verification overlays."""

    @staticmethod
    def render_heatmap(original: np.ndarray, heatmap: np.ndarray) -> np.ndarray:
        heat_u8 = (np.clip(heatmap, 0.0, 1.0) * 255).astype(np.uint8)
        color_map = cv2.applyColorMap(heat_u8, cv2.COLORMAP_JET)
        # Alpha blend with original
        return cv2.addWeighted(original, 0.65, color_map, 0.35, 0)

    @staticmethod
    def draw_overlays(original: np.ndarray, regions: List[DefectRegion]) -> np.ndarray:
        canvas = original.copy()
        for r in regions:
            # Color coding: Red for high confidence / holes, Amber for stain/thread
            if r.label in ("hole", "broken_thread") or r.confidence > 0.8:
                color = (40, 40, 220)   # BGR Red
            else:
                color = (30, 160, 240)  # BGR Amber

            cv2.rectangle(canvas, (r.x, r.y), (r.x + r.w, r.y + r.h), color, 2)

            tag = f"{r.label.upper().replace('_', ' ')}: {int(r.confidence * 100)}%"
            # Label background pill
            font = cv2.FONT_HERSHEY_SIMPLEX
            (tw, th), _ = cv2.getTextSize(tag, font, 0.45, 1)
            cv2.rectangle(canvas, (r.x, max(0, r.y - th - 8)), (r.x + tw + 8, r.y), color, -1)
            cv2.putText(canvas, tag, (r.x + 4, max(th + 2, r.y - 4)), font, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        return canvas


class SyntheticFabricGenerator:
    """
    Generates realistic 512x512 cotton textile samples for instant testing.
    Can create clean fabric (PASS), minor irregularities (REVIEW), or distinct defects (REJECT).
    """

    @staticmethod
    def create_sample(defect_type: Optional[str] = None, blur: bool = False, dark: bool = False) -> np.ndarray:
        w, h = 512, 512
        # Base cotton cloth color: warm ivory / beige (#EDE6DA)
        base = np.zeros((h, w, 3), dtype=np.uint8)
        base[:, :] = [218, 230, 237]  # BGR

        # Add woven thread pattern (interlacing horizontal and vertical threads)
        x_grid = (np.arange(w) % 4 < 2).astype(np.float32)
        y_grid = (np.arange(h) % 4 < 2).astype(np.float32)
        weave = np.outer(y_grid, x_grid) * 12.0 - 6.0

        # Fine random cotton yarn grain
        noise = np.random.normal(0, 5, (h, w, 3))

        cloth = np.clip(base.astype(np.float32) + weave[:, :, None] + noise, 0, 255).astype(np.uint8)

        # Inject requested condition
        if blur:
            cloth = cv2.GaussianBlur(cloth, (35, 35), 0)
            return cloth
        if dark:
            cloth = (cloth * 0.15).astype(np.uint8)
            return cloth

        if defect_type == "hole":
            # Dark puncture with frayed edges
            cx, cy = random.randint(180, 320), random.randint(180, 320)
            radius = random.randint(18, 28)
            cv2.circle(cloth, (cx, cy), radius, (30, 30, 35), -1)
            # Fray effect
            cv2.circle(cloth, (cx, cy), radius + 4, (90, 95, 100), 2)
        elif defect_type == "stain":
            # Irregular yellow-brown machine oil / rust stain
            cx, cy = random.randint(160, 340), random.randint(160, 340)
            stain_layer = np.zeros((h, w, 3), dtype=np.uint8)
            axes = (random.randint(30, 55), random.randint(20, 40))
            angle = random.randint(0, 180)
            cv2.ellipse(stain_layer, (cx, cy), axes, angle, 0, 360, (20, 90, 140), -1)  # BGR oily brown
            stain_layer = cv2.GaussianBlur(stain_layer, (31, 31), 0)
            mask = (stain_layer > 0)
            cloth[mask] = cv2.addWeighted(cloth, 0.45, stain_layer, 0.55, 0)[mask]
        elif defect_type == "broken_thread":
            # Snag / broken yarn line
            x1 = random.randint(120, 200)
            y1 = random.randint(140, 360)
            x2 = x1 + random.randint(140, 220)
            y2 = y1 + random.randint(-15, 15)
            cv2.line(cloth, (x1, y1), (x2, y2), (20, 20, 20), 3)
            # Frayed fiber ends
            for px in range(x1, x2, 10):
                cv2.line(cloth, (px, y1 - 4), (px, y1 + 4), (50, 50, 50), 1)
        elif defect_type == "weave_anomaly":
            # Displaced loose density warp
            y1 = random.randint(150, 320)
            cloth[y1:y1 + 18, :] = np.clip(cloth[y1:y1 + 18, :].astype(np.float32) + 28, 0, 255).astype(np.uint8)

        return cloth


_MODEL_CACHE: Dict[str, object] = {}


def _synthetic_refs(preprocessor: "OpenCVPreprocessor", n: int, seed: int):
    state = (random.getstate(), np.random.get_state())
    random.seed(seed), np.random.seed(seed)
    refs = [preprocessor.preprocess(SyntheticFabricGenerator.create_sample()) for _ in range(n)]
    random.setstate(state[0]); np.random.set_state(state[1])
    return refs


def get_nominal_model(preprocessor: "OpenCVPreprocessor"):
    """Return the detector: PatchCore (CNN features) if torch + local backbone weights exist, else the
    lightweight hand-crafted nearest-neighbour model. If no trained model file exists yet, bootstrap one from
    SYNTHETIC defect-free fabric so the demo runs out of the box (recorded in model.meta['trained_on']).
    For real use, enrol real defect-free photos of the product (python -m ai.train_nominal <folder>).
    """
    if settings.DETECTOR == "patchcore":
        try:
            from ai.patchcore_model import PatchCoreModel
            weights = Path(settings.PATCHCORE_WEIGHTS_PATH)
            if not weights.exists():
                raise FileNotFoundError(f"backbone weights missing: {weights}")
            path = Path(settings.PATCHCORE_MODEL_PATH)
            if str(path) in _MODEL_CACHE:
                return _MODEL_CACHE[str(path)]
            if path.exists():
                model = PatchCoreModel.load(path, weights)
            else:
                logger.warning("No PatchCore model at %s; bootstrapping from synthetic fabric (~1 min, once)", path)
                model = PatchCoreModel(weights).fit(
                    _synthetic_refs(preprocessor, 40, 7), calib_images=_synthetic_refs(preprocessor, 12, 8),
                    source="BOOTSTRAP: synthetic cotton generator (not real fabric)", margin=1.15)
                model.save(path)
            _MODEL_CACHE[str(path)] = model
            return model
        except Exception as e:  # torch/weights unavailable -> fall back, loudly
            logger.warning("PatchCore unavailable (%s); falling back to hand-crafted model", e)

    path = Path(settings.NOMINAL_MODEL_PATH)
    if str(path) in _MODEL_CACHE:
        return _MODEL_CACHE[str(path)]
    if path.exists():
        model = NominalFabricModel.load(path)
    else:
        logger.warning("No nominal model at %s; bootstrapping from synthetic fabric", path)
        model = NominalFabricModel().fit(_synthetic_refs(preprocessor, 40, 7),
                                         source="BOOTSTRAP: synthetic cotton generator (not real fabric)")
        model.save(path)
    _MODEL_CACHE[str(path)] = model
    return model


class InspectionPipeline:
    """End-to-end inspection pipeline matching Slide 6 & 7."""

    PASS_THRESHOLD = 1.0 / 3.0     # image score below this: nothing outside the range of good fabric
    REVIEW_THRESHOLD = 2.0 / 3.0   # below this: uncertain -> supervisor; above: strong anomaly -> reject candidate

    def __init__(self, storage_dir: str, model: Optional[NominalFabricModel] = None):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.quality_gate = ImageQualityGate()
        self.preprocessor = OpenCVPreprocessor()
        self.model = model or get_nominal_model(self.preprocessor)
        self.anomaly_engine = NominalAnomalyEngine(self.model)

    def process_image(self, image_np: np.ndarray, batch_code: str, unit_seq: int = 1) -> InspectionResult:
        # Step 1: Image Quality Gate
        qg = self.quality_gate.check(image_np)
        if not qg.passed:
            # Save original as failed gate
            fname = f"{batch_code}_u{unit_seq}_{uuid.uuid4().hex[:6]}_qgfail.jpg"
            fpath = self.storage_dir / fname
            cv2.imwrite(str(fpath), image_np)

            return InspectionResult(
                quality_gate=qg,
                triage="REJECT",
                anomaly_score=1.0,
                defect_regions=[],
                image_filename=fname,
                heatmap_filename=None,
                bbox_filename=None,
                model_used="QualityGate-RuleFilter",
                defect_breakdown={"quality_gate_failed": 1}
            )

        # Step 2: OpenCV Preprocessing (CLAHE + Normalisation)
        processed = self.preprocessor.preprocess(image_np)

        # Step 3: Anomaly scoring & localisation
        anomaly_score, heatmap, defect_regions = self.anomaly_engine.compute_anomaly(processed)

        # Step 4: Triage — the system proposes, the supervisor decides
        if anomaly_score < self.PASS_THRESHOLD:
            triage = "PASS"
        elif anomaly_score < self.REVIEW_THRESHOLD:
            triage = "REVIEW"
        else:
            triage = "REJECT"

        # Step 5: Render Visualisation Overlays
        heatmap_overlay = Visualizer.render_heatmap(processed, heatmap)
        bbox_overlay = Visualizer.draw_overlays(processed, defect_regions)

        # Save artifacts
        prefix = f"{batch_code}_u{unit_seq}_{uuid.uuid4().hex[:6]}"
        orig_fname = f"{prefix}_orig.jpg"
        heat_fname = f"{prefix}_heatmap.jpg"
        bbox_fname = f"{prefix}_bbox.jpg"

        cv2.imwrite(str(self.storage_dir / orig_fname), processed)
        cv2.imwrite(str(self.storage_dir / heat_fname), heatmap_overlay)
        cv2.imwrite(str(self.storage_dir / bbox_fname), bbox_overlay)

        # Count breakdown
        breakdown: Dict[str, int] = {}
        for r in defect_regions:
            breakdown[r.label] = breakdown.get(r.label, 0) + 1

        return InspectionResult(
            quality_gate=qg,
            triage=triage,
            anomaly_score=round(anomaly_score, 4),
            defect_regions=defect_regions,
            image_filename=orig_fname,
            heatmap_filename=heat_fname,
            bbox_filename=bbox_fname,
            model_used=self.model.meta.get("tag", "unknown"),
            defect_breakdown=breakdown
        )
