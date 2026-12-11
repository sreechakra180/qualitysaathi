"""
Real-fabric benchmark on the public AITEX fabric image database (CC0), 7 fabric types.

Protocol (one model per fabric, because a product is registered with its own reference photos):
  * Defect-free strips (20/fabric): 10 -> model memory bank, 4 -> threshold calibration, 6 -> held-out negatives.
  * Defective strips are split by STRIP into validation (1/3, for tuning) and test (2/3, reported once).
  * Strips (4096x256) are cut into 16 tiles of 256x256; a tile is "defective" if >= MIN_MASK_PX mask pixels fall in it.
  * The model never sees a defect image or a defect label during training.

Run:  python -m ai.benchmark_aitex [--data ../datasets/aitex] [--split test|val]
Metrics are per 256x256 tile (one tile ~ one photographed unit). Lab imagery, not shop-floor phone photos.
"""
import argparse
import base64
import io
import json
import os
import sys
import zlib
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ai.nominal_model import NominalFabricModel, MODEL_TAG  # noqa: E402
from ai.pipeline import OpenCVPreprocessor, NominalAnomalyEngine  # noqa: E402

TILE = 256
MIN_MASK_PX = 100
MAX_MASK_BYTES = 20_000_000


def load_mask(ann, shape):
    full = np.zeros(shape, np.uint8)
    cls_map = np.zeros(shape, np.int16)
    titles = {}
    for o in ann["objects"]:
        b = o["bitmap"]
        d = zlib.decompressobj().decompress(base64.b64decode(b["data"]), MAX_MASK_BYTES)
        m = np.array(Image.open(io.BytesIO(d)))
        x, y = b["origin"]
        h, w = m.shape
        sl = (slice(y, y + h), slice(x, x + w))
        full[sl] |= m.astype(np.uint8)
        cid = len(titles) + 1
        titles[cid] = o["classTitle"]
        cls_map[sl][m > 0] = cid
    return full, cls_map, titles


def tiles_of(strip):
    return [strip[:, i * TILE:(i + 1) * TILE] for i in range(strip.shape[1] // TILE)]


def prep(pre, tile_gray):
    bgr = cv2.cvtColor(tile_gray, cv2.COLOR_GRAY2BGR)
    return bgr if pre is None else pre.preprocess(bgr)   # pre=None: raw tile (PatchCore uses ImageNet features)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[2] / "datasets" / "aitex"))
    ap.add_argument("--split", default="test", choices=["test", "val"])
    ap.add_argument("--margin", type=float, default=1.15, help="threshold = margin x worst good patch on calibration tiles")
    ap.add_argument("--patch", type=int, default=32, help="patch window in px on the 512x512 model input")
    ap.add_argument("--model", default="knn", choices=["knn", "patchcore"])
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "benchmarks"))
    a = ap.parse_args()
    import ai.nominal_model as nm
    nm.PATCH, nm.STRIDE = a.patch, max(4, a.patch // 2)
    root = Path(a.data) / "ds"
    pre = OpenCVPreprocessor() if a.model == "knn" else None

    names = sorted(os.listdir(root / "img"))
    parse = lambda n: (n[:-4].split("_")[-2], n[:-4].split("_")[-1])      # (defect code, fabric code)
    good = defaultdict(list); bad = defaultdict(list)
    for n in names:
        code, fab = parse(n)
        ann = json.load(open(root / "ann" / f"{n}.json"))
        if code == "000":
            good[fab].append(n)
        elif ann["objects"]:
            bad[fab].append(n)
    rng = np.random.RandomState(0)

    per_fabric, all_scores, all_labels = {}, [], []
    cls_hits = defaultdict(lambda: [0, 0])
    tot = defaultdict(float)
    for fab in sorted(good):
        g = list(good[fab]); rng.shuffle(g)
        fit_s, cal_s, neg_s = g[:10], g[10:14], g[14:]
        b = sorted(bad.get(fab, []))
        sel = [n for i, n in enumerate(b) if (i % 3 == 0) == (a.split == "val")]
        read = lambda n: np.array(Image.open(root / "img" / n).convert("L"))
        if a.model == "knn":
            fit_t = [prep(pre, t) for n in fit_s for t in tiles_of(read(n))]
            cal_t = [prep(pre, t) for n in cal_s for t in tiles_of(read(n))]
            model = NominalFabricModel().fit(fit_t, source=f"AITEX fabric {fab}", calib_images=cal_t, margin=a.margin)
        else:
            from ai.patchcore_model import PatchCoreModel
            from core.config import settings
            wp = Path(settings.PATCHCORE_WEIGHTS_PATH)
            cache = Path(a.out) / "_cache" / f"patchcore_fabric{fab}.npz"
            if cache.exists():
                model = PatchCoreModel.load(cache, wp)
            else:
                fit_t = [prep(pre, t) for n in fit_s for t in tiles_of(read(n))]
                cal_t = [prep(pre, t) for n in cal_s for t in tiles_of(read(n))]
                model = PatchCoreModel(wp).fit(fit_t, source=f"AITEX fabric {fab}", calib_images=cal_t, margin=1.0)
                model.save(cache)
            model.tau = model.tau * a.margin   # cached tau is at margin 1.0
        eng = NominalAnomalyEngine(model)
        print(f"  fabric {fab}: trained (tau={model.tau:.3f})", flush=True)

        def score(img):
            ratio_map, ratio = model.score_map(img)
            return ratio_map, ratio

        neg_ratios = [score(prep(pre, t))[1] for n in neg_s for t in tiles_of(read(n))]
        pos_ratios, loc_hit, pos_cls = [], 0, []
        for n in sel:
            strip = read(n)
            ann = json.load(open(root / "ann" / f"{n}.json"))
            mask, cmap, titles = load_mask(ann, strip.shape)
            for i, t in enumerate(tiles_of(strip)):
                mt = mask[:, i * TILE:(i + 1) * TILE]
                if mt.sum() < MIN_MASK_PX:
                    continue
                img = prep(pre, t)
                rmap, ratio = score(img)
                pos_ratios.append(ratio)
                ids = cmap[:, i * TILE:(i + 1) * TILE][mt > 0]
                title = titles[int(np.bincount(ids[ids > 0]).argmax())] if (ids > 0).any() else "unknown"
                flagged = ratio >= 1.0
                cls_hits[title][0] += int(flagged); cls_hits[title][1] += 1
                regions = eng._extract_regions(rmap, img)
                m512 = cv2.resize(mt, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
                if any(m512[r.y:r.y + r.h, r.x:r.x + r.w].any() for r in regions):
                    loc_hit += 1
        neg = np.array(neg_ratios); pos = np.array(pos_ratios)
        if len(pos) == 0:
            per_fabric[fab] = {"note": "no defective tiles in this split"}; continue
        auc = roc_auc_score(np.r_[np.zeros(len(neg)), np.ones(len(pos))], np.r_[neg, pos])
        per_fabric[fab] = {
            "good_tiles": len(neg), "defective_tiles": len(pos),
            "false_positive_rate": float((neg >= 1).mean()),
            "recall": float((pos >= 1).mean()),
            "missed_defect_rate": float((pos < 1).mean()),
            "strong_reject_recall": float((pos >= 2).mean()),
            "localisation_hit_rate": loc_hit / len(pos),
            "auroc": float(auc), "tau": model.tau,
        }
        all_scores += list(neg) + list(pos); all_labels += [0] * len(neg) + [1] * len(pos)
        for k, v in (("neg", len(neg)), ("pos", len(pos)), ("fp", int((neg >= 1).sum())),
                     ("tp", int((pos >= 1).sum())), ("loc", loc_hit)):
            tot[k] += v

    summary = {
        "dataset": "AITEX (CC0), 7 fabrics, 4096x256 strips -> 256x256 tiles", "model": MODEL_TAG if a.model == "knn" else "patchcore-wrn50-v1", "split": a.split, "margin": a.margin, "patch": a.patch,
        "pooled": {
            "good_tiles": int(tot["neg"]), "defective_tiles": int(tot["pos"]),
            "false_positive_rate": tot["fp"] / max(1, tot["neg"]),
            "recall": tot["tp"] / max(1, tot["pos"]),
            "missed_defect_rate": 1 - tot["tp"] / max(1, tot["pos"]),
            "localisation_hit_rate": tot["loc"] / max(1, tot["pos"]),
            "pooled_auroc_single_threshold_ratio": float(roc_auc_score(all_labels, all_scores)),
        },
        "per_fabric": per_fabric,
        "recall_by_defect_type": {k: {"flagged": v[0], "tiles": v[1], "recall": v[0] / v[1]} for k, v in sorted(cls_hits.items())},
        "caveats": ["Lab imagery from an industrial rig, not smartphone photos on a shop floor.",
                    "Per-fabric models; model never saw a defect or a defect label.",
                    "Tile = 256x256 crop; AITEX masks are small, so tiles with <100 mask px are excluded."],
    }
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / f"aitex_results_{a.model}_{a.split}_m{a.margin}_p{a.patch}.json").write_text(json.dumps(summary, indent=2))
    p = summary["pooled"]
    print(f"[{a.split}] good tiles {p['good_tiles']}, defective tiles {p['defective_tiles']}")
    print(f"false-positive rate {p['false_positive_rate']:.1%} | recall {p['recall']:.1%} | missed {p['missed_defect_rate']:.1%} | "
          f"localisation hit {p['localisation_hit_rate']:.1%}")
    for f, r in per_fabric.items():
        if "note" in r: print(f"  fabric {f}: {r['note']}"); continue
        print(f"  fabric {f}: FPR {r['false_positive_rate']:.1%} recall {r['recall']:.1%} AUROC {r['auroc']:.3f} "
              f"(good {r['good_tiles']}, defect {r['defective_tiles']})")
    print("recall by defect type:", {k: f"{v['flagged']}/{v['tiles']}" for k, v in summary['recall_by_defect_type'].items()})


if __name__ == "__main__":
    main()
