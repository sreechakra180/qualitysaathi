"""Records one inspected image (real upload, simulated capture or seed) as evidence."""
import numpy as np
from sqlalchemy.orm import Session

from core.models import Batch, Inspection, Defect, StatusEnum
from core.stats import recompute_batch_stats
from ai.pipeline import InspectionPipeline, InspectionResult


def record_inspection(db: Session, pipeline: InspectionPipeline, batch: Batch, image: np.ndarray):
    """Run the pipeline on `image`, persist Inspection + Defect rows, refresh batch stats."""
    unit_seq = batch.inspected_units + 1
    result: InspectionResult = pipeline.process_image(image, batch.batch_code, unit_seq)

    if not result.quality_gate.passed:
        # Retake request: kept for audit, but not a triage outcome and not inspection evidence.
        triage_enum = StatusEnum.PENDING
    else:
        triage_enum = StatusEnum(result.triage)

    inspection = Inspection(
        batch_id=batch.id,
        unit_sequence=unit_seq,
        image_url=result.image_filename,
        heatmap_url=result.heatmap_filename,
        bbox_url=result.bbox_filename,
        quality_gate_pass=result.quality_gate.passed,
        blur_score=result.quality_gate.blur_score,
        brightness_score=result.quality_gate.brightness_score,
        anomaly_score=result.anomaly_score,
        triage_status=triage_enum,
        defect_regions=[r.to_dict() for r in result.defect_regions],
        model_used=result.model_used,
        human_verified=False,
    )
    db.add(inspection)
    db.flush()

    # AI-proposed defect regions stay unconfirmed until a supervisor decides.
    for r in result.defect_regions:
        db.add(Defect(
            batch_id=batch.id,
            inspection_id=inspection.id,
            defect_type=r.label,
            confidence=r.confidence,
            bbox={"x": r.x, "y": r.y, "w": r.w, "h": r.h},
            is_confirmed=False,
        ))

    db.flush()
    recompute_batch_stats(batch, db)
    db.commit()
    db.refresh(inspection)
    return inspection, result


def apply_human_verdict(db: Session, inspection: Inspection, verdict: StatusEnum,
                        supervisor_name: str, notes, verified_at, defect_type=None) -> None:
    """Supervisor decision: updates the inspection, confirms/unconfirms its defects, refreshes stats."""
    inspection.human_verified = True
    inspection.human_verdict = verdict
    inspection.verified_by = supervisor_name
    inspection.verified_at = verified_at
    inspection.verification_notes = notes
    # The supervisor, not the detector, has the last word on what the defect is.
    if verdict == StatusEnum.REJECT and defect_type and inspection.defect_regions:
        inspection.defect_regions = [dict(r, label=defect_type, label_source="supervisor")
                                     for r in inspection.defect_regions]
    for d in db.query(Defect).filter(Defect.inspection_id == inspection.id).all():
        d.is_confirmed = (verdict == StatusEnum.REJECT)
        if verdict == StatusEnum.REJECT and defect_type:
            d.defect_type = defect_type
    db.flush()
    recompute_batch_stats(inspection.batch, db)
