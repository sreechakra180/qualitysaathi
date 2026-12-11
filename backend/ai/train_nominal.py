"""
Enrol real defect-free fabric photos and (re)train the nominal model. Needs NO defect images.

Usage:  python -m ai.train_nominal  <folder-of-good-fabric-photos>  [--out PATH]
Trains the detector selected by settings.DETECTOR (default: PatchCore).
Use 30+ photos of defect-free fabric taken the way the line will photograph it (same distance, lamp, phone).
After training, restart the server so the new model is loaded.
"""
import argparse
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ai.nominal_model import NominalFabricModel  # noqa: E402
from ai.pipeline import OpenCVPreprocessor, ImageQualityGate  # noqa: E402
from core.config import settings  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--out", default=None, help="default depends on settings.DETECTOR")
    a = ap.parse_args()

    pre, gate = OpenCVPreprocessor(), ImageQualityGate()
    imgs, skipped = [], 0
    for p in sorted(Path(a.folder).iterdir()):
        if p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".bmp"):
            continue
        im = cv2.imread(str(p))
        if im is None or not gate.check(im).passed:
            skipped += 1
            continue
        imgs.append(pre.preprocess(im))
    print(f"{len(imgs)} usable reference images ({skipped} skipped: unreadable or failed quality gate)")
    src = f"real reference photos: {Path(a.folder).name}"
    if settings.DETECTOR == "patchcore":
        from ai.patchcore_model import PatchCoreModel
        k = max(3, len(imgs) // 4)                      # hold out ~25% (>=3) for threshold calibration
        model = PatchCoreModel(Path(settings.PATCHCORE_WEIGHTS_PATH)).fit(
            imgs[k:], calib_images=imgs[:k], source=src, margin=1.0)
        out = a.out or settings.PATCHCORE_MODEL_PATH
    else:
        model = NominalFabricModel().fit(imgs, source=src)
        out = a.out or settings.NOMINAL_MODEL_PATH
    model.save(Path(out))
    print("saved", out, "| detector:", model.meta["tag"], "| tau =", round(model.tau, 3),
          "| bank patches =", model.meta["n_bank_patches"])


if __name__ == "__main__":
    main()
