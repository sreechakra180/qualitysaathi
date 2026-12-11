# Real-fabric benchmark — AITEX (CC0)

**Data/protocol (both models):** AITEX Fabric Image Database, 7 fabrics, 4096x256 strips cut into 256x256 tiles (lab imagery, **not** smartphone shop-floor photos). One model per fabric; per fabric 10 defect-free strips -> memory bank, 4 -> threshold calibration, 6 -> held-out good tiles. Defective strips split by strip: 1/3 validation (tuning), 2/3 test (run once, settings frozen). Models never see a defect or a defect label.

## Headline: PatchCore (`patchcore-wrn50-v1`) — sealed test, 576 good / 82 defective tiles

Pretrained ImageNet WideResNet-50-2 features (layer2+3), coreset memory bank, nearest-neighbour scoring, default sensitivity 1.0 (no tuning on top).

| Metric | PatchCore | Earlier hand-crafted baseline |
|---|---|---|
| False-positive rate | **2.3%** | 3.5% |
| Recall (defective tiles flagged) | **47.6%** (39/82) | 19.5% (16/82) |
| Missed-defect rate | 52.4% | 80.5% |
| Localisation hit rate | 43.9% | 6.1% |

Validation split (for reference): PatchCore 78.6% recall @ 1.6% FPR.

| Fabric | FPR | Recall | AUROC | Defective tiles |
|---|---|---|---|---|
| 00 | 1.0% | 75.0% | 0.997 | 4 |
| 01 | 2.1% | 85.7% | 0.996 | 7 |
| 02 | 0.0% | 87.5% | 1.000 | 8 |
| 03 | 2.1% | **34.5%** | 0.914 | **58** |
| 04 | 4.2% | 100% | 1.000 | 3 |
| 05 | — | — | — | 0 in this split |
| 06 | 4.2% | 0.0% | 0.875 | 2 |

By defect type (flagged/tiles): broken yarn 6/6, crease 4/4, contamination 1/1, broken end 5/7, curling 3/4, nep 2/3, cut selvage 1/4, **broken pick 17/53**.

### How to read this honestly
* Most of the miss rate is one fabric/defect combination: fabric 03 holds 58 of the 82 test defects (mostly broken pick, a thin line defect). Excluding fabric 03, recall is 19/24 = 79%. Small per-fabric counts (2-8 tiles) mean wide uncertainty.
* Per-fabric AUROC is 0.91-1.00, so ranking is strong; the miss rate is mainly a threshold/thin-defect problem, not a model that cannot separate good from defective.
* Quotable claim: "On AITEX lab fabric, a normal-only PatchCore model flagged about 48% of annotated defect tiles at about 2% false positives (79% excluding the hardest fabric), up from 20% for our hand-crafted baseline." No claim about shop-floor phone photos.
* Not yet integrated into the running app (the app still uses `nominal-patch-knn-v1`). PatchCore on CPU is ~0.5 s per image.

Reproduce: `python -m ai.benchmark_aitex --model patchcore --split test --margin 1.0` (JSON in this folder; trained models cached in `_cache/`).

---
## Earlier baseline: `nominal-patch-knn-v1` (hand-crafted patch features)
Frozen settings: 16-px patch, sensitivity 0.8, chosen on validation only.

**Model:** `nominal-patch-knn-v1` (normal-only patch memory bank, hand-crafted features; never sees a defect or a defect label)
**Data:** AITEX Fabric Image Database, 7 fabrics, 4096×256 strips cut into 256×256 tiles. Lab imagery, **not** smartphone shop-floor photos.
**Protocol:** one model per fabric. Per fabric: 10 defect-free strips -> memory bank, 4 -> threshold calibration, 6 -> held-out good tiles. Defective strips split by strip: 1/3 validation (tuning), 2/3 test (run once, settings frozen before running).
**Frozen settings:** 16-px patch window, sensitivity (margin) 0.8 — chosen on the validation split only.

## Sealed test result (576 good tiles, 82 defective tiles)

| Metric | Value |
|---|---|
| False-positive rate (good tiles flagged) | 3.5% |
| Recall (defective tiles flagged) | **19.5%** |
| Missed-defect rate | 80.5% |
| Localisation hit rate | 6.1% |

| Fabric | False positives | Recall | AUROC | Defective tiles |
|---|---|---|---|---|
| 00 | 2.1% | 0.0% | 0.852 | 4 |
| 01 | 6.2% | 28.6% | 0.938 | 7 |
| 02 | 4.2% | 50.0% | 0.930 | 8 |
| 03 | 4.2% | 10.3% | 0.766 | **58** |
| 04 | 0.0% | 66.7% | 0.979 | 3 |
| 05 | — | — | — | 0 (none in this split) |
| 06 | 4.2% | 100% | 0.984 | 2 |

By defect type (flagged / tiles): broken yarn 6/6, cut selvage 2/4, weft curling 2/4, broken end 1/7, crease 1/4, **broken pick 4/53**, nep 0/3, contamination 0/1.

## How to read this honestly

* The test number is much worse than validation (57% recall) because the test split is dominated by **fabric 03 / broken pick** (53 of 82 tiles), a thin line defect this model essentially cannot see. The validation split was mostly easy weft cracks.
* Excluding fabric 03, pooled recall is 10/24 = 42%. Small per-fabric counts mean wide uncertainty.
* The model does **rank** tiles reasonably (per-fabric AUROC 0.85–0.98 except fabric 03 at 0.77), so a CNN-feature backbone (true PatchCore) is the expected fix; this is not yet measured.
* **Do not claim** detection accuracy beyond: "about 20% of annotated defect tiles flagged at about 3.5% false positives on AITEX lab data with hand-crafted features; a pretrained-feature model is the next step."
* The synthetic-fabric 100% in `ai/evaluate_synthetic.py` validates pipeline mechanics only.

Reproduce: `python -m ai.benchmark_aitex --split test --margin 0.8 --patch 16` (raw JSON in this folder).
