"""
Held-out evaluation of the nominal model on SYNTHETIC fabric (different random seed from training).

Run:  python -m ai.evaluate_synthetic
Reports flag rate on clean units (false positives) and detection rate per defect type, with lighting jitter.
IMPORTANT: synthetic data only. This validates the pipeline mechanics, NOT accuracy on real fabric.
"""
import random
import sys
import numpy as np
import cv2
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ai.pipeline import InspectionPipeline, SyntheticFabricGenerator  # noqa: E402
from core.config import settings  # noqa: E402


def jitter(img, rng):
    g = rng.uniform(0.85, 1.15)
    return np.clip(img.astype(np.float32) * g, 0, 255).astype(np.uint8)


def run(n_clean=100, n_each=40, seed=2026):
    random.seed(seed); np.random.seed(seed); rng = np.random.RandomState(seed)
    pipe = InspectionPipeline(storage_dir=str(Path(settings.UPLOAD_DIR) / "_eval"))
    print("model:", pipe.model.meta.get("tag"), "| trained on:", pipe.model.meta.get("trained_on"),
          "| tau=%.3f" % pipe.model.tau)
    res = {}
    for kind in [None, "hole", "stain", "broken_thread", "weave_anomaly"]:
        n = n_clean if kind is None else n_each
        outs = []
        for _ in range(n):
            img = jitter(SyntheticFabricGenerator.create_sample(defect_type=kind), rng)
            r = pipe.process_image(img, "EVAL", 1)
            outs.append(r)
        res[kind or "clean"] = outs
    for k, rs in res.items():
        n_retake = sum(1 for r in rs if not r.quality_gate.passed)
        print(f"  [{k}] {n_retake}/{len(rs)} frames blocked by the image-quality gate (retake) and excluded below")
        res[k] = [r for r in rs if r.quality_gate.passed]
    flagged = lambda rs: np.mean([r.triage != "PASS" for r in rs]) if rs else float("nan")
    rejected = lambda rs: np.mean([r.triage == "REJECT" for r in rs]) if rs else float("nan")
    print(f"clean (n={len(res['clean'])}): flagged {flagged(res['clean']):.1%} (false-positive rate), rejected {rejected(res['clean']):.1%}")
    miss = tot = 0
    for k in ["hole", "stain", "broken_thread", "weave_anomaly"]:
        rs = res[k]
        typed = np.mean([bool(r.defect_regions) and r.defect_regions[0].label == k for r in rs]) if rs else float("nan")
        print(f"{k:14s} (n={len(rs)}): detected {flagged(rs):.1%}, strong-reject {rejected(rs):.1%}, suggested type correct {typed:.1%}")
        miss += sum(1 for r in rs if r.triage == "PASS"); tot += len(rs)
    print(f"overall missed-defect rate: {miss/max(tot,1):.1%} ({miss}/{tot})")


if __name__ == "__main__":
    run()
