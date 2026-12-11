"""
Demo seed — DEMO DATA ONLY (synthetic fabric images, illustrative people/company names).

Every number on the seeded batches is DERIVED from real inspection rows produced by running the
actual pipeline on synthetic fabric images; nothing is typed in to match a slide. For each AI
flag the seeded supervisor records a verdict equal to the synthetic image's known ground truth,
and the seed prints how the detector compared against that ground truth.
"""
import random
from datetime import datetime, timedelta

import numpy as np
from sqlalchemy.orm import Session

from core.database import SessionLocal, Base, engine
from core.models import Product, Batch, StatusEnum
from core.config import settings
from core.inspection_service import record_inspection, apply_human_verdict
from core.stats import recompute_batch_stats, primary_defect_label
from ai.pipeline import SyntheticFabricGenerator, InspectionPipeline
from api.passport import generate_passport_for_batch

DEMO_BATCH_1142_UNITS = 50        # produced
DEMO_BATCH_1142_PRESETS = (       # 41 inspected -> 82% coverage; 9 units honestly left uninspected
    ["clean"] * 30 + ["hole"] * 4 + ["stain"] * 3 + ["broken_thread"] * 3 + ["weave_anomaly"] * 1
)


def _seed_batch(db, pipeline, batch, presets, verifier=None, resolve=True):
    """Run `presets` through the real pipeline; optionally record supervisor verdicts."""
    rows = []
    for preset in presets:
        img = SyntheticFabricGenerator.create_sample(defect_type=None if preset == "clean" else preset)
        insp, result = record_inspection(db, pipeline, batch, img)
        truth = StatusEnum.PASS if preset == "clean" else StatusEnum.REJECT
        det_label = primary_defect_label(insp) if insp.defect_regions else None  # before supervisor edits
        rows.append((preset, truth, insp, det_label))
        needs_decision = insp.quality_gate_pass and insp.triage_status != StatusEnum.PASS
        if resolve and verifier and needs_decision:
            apply_human_verdict(db, insp, truth, verifier,
                                "Demo: verdict taken from known ground truth of the synthetic sample.",
                                datetime.utcnow() - timedelta(minutes=45),
                                defect_type=None if preset == "clean" else preset)
            db.commit()
    return rows


def _print_detector_vs_truth(rows):
    tp = sum(1 for _, t, i, _l in rows if t == StatusEnum.REJECT and i.triage_status != StatusEnum.PASS)
    fn = sum(1 for _, t, i, _l in rows if t == StatusEnum.REJECT and i.triage_status == StatusEnum.PASS)
    fp = sum(1 for _, t, i, _l in rows if t == StatusEnum.PASS and i.triage_status != StatusEnum.PASS)
    tn = sum(1 for _, t, i, _l in rows if t == StatusEnum.PASS and i.triage_status == StatusEnum.PASS)
    print(f"[SEED] Detector vs synthetic ground truth (flag = REVIEW/REJECT): "
          f"TP={tp} FN={fn} FP={fp} TN={tn}. Synthetic data only; not a real-fabric accuracy claim.")
    typed = [(p, l) for p, t, i, l in rows if t == StatusEnum.REJECT and l]
    right = sum(1 for p, l in typed if p == l)
    print(f"[SEED] Suggested defect-TYPE labels correct on {right}/{len(typed)} flagged defective units; "
          "the supervisor's confirmed type is what gets recorded.")


def seed_database():
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        if db.query(Product).first():
            print("[SEED] Database already contains records. Skipping seed.")
            return

        random.seed(1142)
        np.random.seed(1142)
        print("[SEED] Seeding DEMO data (synthetic fabric images; every count derived from stored inspections)...")

        cotton = Product(
            name="Cotton Fabric · 220 GSM", category="textile", spec_version="v1.3 (approved)", gsm=220,
            defect_categories=["hole", "stain", "broken_thread", "weave_anomaly"],
            description="Plain weave combed cotton sheeting, 220 GSM specification.",
        )
        silk = Product(
            name="Mulberry Silk Weave · 90 GSM", category="textile", spec_version="v2.1", gsm=90,
            defect_categories=["filament_snag", "dye_smear", "slub_variation"],
            description="Registered product (inspection model not yet configured for this spec).",
        )
        packaging = Product(
            name="Corrugated Garment Box · 350 GSM", category="packaging", spec_version="v1.0", gsm=350,
            defect_categories=["crush_damage", "misaligned_print", "crease_split"],
            description="Future-scope product family (not yet supported by the detector).",
        )
        db.add_all([cotton, silk, packaging])
        db.commit()

        pipeline = InspectionPipeline(storage_dir=settings.UPLOAD_DIR)

        # ── Completed, owner-approved demo batch ─────────────────────────────
        b1 = Batch(
            batch_code="QSA-1142", product_id=cotton.id, manufacturer_name="Sri Lakshmi Textiles (demo)",
            total_units=DEMO_BATCH_1142_UNITS, supervisor_name="R. Kumar", supervisor_shift="Shift B",
            owner_name="S. Murthy", status=StatusEnum.PENDING,
            notes="DEMO DATA: synthetic fabric images.",
        )
        db.add(b1)
        db.commit()
        db.refresh(b1)

        presets = list(DEMO_BATCH_1142_PRESETS)
        random.shuffle(presets)
        rows = _seed_batch(db, pipeline, b1, presets, verifier="R. Kumar")
        _print_detector_vs_truth(rows)

        b1.owner_approved = True
        b1.owner_approved_at = datetime.utcnow()
        b1.status = StatusEnum.PASS if b1.defect_units < b1.inspected_units * 0.08 else StatusEnum.REVIEW
        b1.synced_to_cloud = False  # not synced until a real sync happens
        recompute_batch_stats(b1, db)
        db.commit()
        passport = generate_passport_for_batch(b1, db)
        print(f"[SEED] {b1.batch_code}: inspected {b1.inspected_units}/{b1.total_units} "
              f"({b1.coverage_pct:.1f}%), passed {b1.passed_units}, defects {b1.defect_units}; "
              f"passport {passport.passport_code}")

        # ── In-progress batch with unresolved AI flags (shows the approval gate) ──
        b2 = Batch(
            batch_code="QSA-1143", product_id=cotton.id, manufacturer_name="Sri Lakshmi Textiles (demo)",
            total_units=40, supervisor_name="A. Verma", supervisor_shift="Shift A",
            owner_name="S. Murthy", status=StatusEnum.PENDING,
            notes="DEMO DATA: in-progress run; flagged captures await supervisor verification.",
        )
        db.add(b2)
        db.commit()
        db.refresh(b2)
        _seed_batch(db, pipeline, b2, ["clean", "broken_thread", "clean"], verifier=None, resolve=False)
        print(f"[SEED] {b2.batch_code}: inspected {b2.inspected_units}/{b2.total_units}; "
              "AI flags left unverified on purpose.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
