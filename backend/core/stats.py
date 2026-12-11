"""
Single source of truth for batch statistics.

Every number shown to a buyer (inspected, passed, defects, coverage, photograph count)
is DERIVED from the inspection rows, never typed in by hand. This is what makes the
"records reflect what was actually inspected" claim true.

Counting rules:
- A capture that failed the image-quality gate is a retake request, not an inspection:
  it never counts towards inspected units, passed units or photographs on record.
- The effective status of an inspection is the supervisor's verdict when one exists,
  otherwise the AI's proposed triage.
- Uninspected units are never counted as passed.
"""
from typing import Dict, List
from sqlalchemy.orm import Session

from core.models import Batch, Inspection, StatusEnum


def valid_inspections(batch_id: str, db: Session) -> List[Inspection]:
    """Inspections that passed the image-quality gate (i.e. real inspection evidence)."""
    return db.query(Inspection).filter(
        Inspection.batch_id == batch_id,
        Inspection.quality_gate_pass == True,  # noqa: E712
    ).order_by(Inspection.unit_sequence).all()


def effective_status(insp: Inspection) -> StatusEnum:
    if insp.human_verified and insp.human_verdict is not None:
        return insp.human_verdict
    return insp.triage_status


def needs_verification(insp: Inspection) -> bool:
    """AI proposed REVIEW/REJECT and no supervisor has decided yet."""
    return (not insp.human_verified) and insp.triage_status in (StatusEnum.REVIEW, StatusEnum.REJECT)


def primary_defect_label(insp: Inspection) -> str:
    regions = insp.defect_regions or []
    if not regions:
        return "supervisor_flagged"
    best = max(regions, key=lambda r: r.get("confidence", 0))
    return best.get("label", "unclassified")


def defect_breakdown(inspections: List[Inspection]) -> Dict[str, int]:
    """Defective UNITS by their primary defect type. Sums to the batch's defect_units."""
    out: Dict[str, int] = {}
    for insp in inspections:
        if effective_status(insp) == StatusEnum.REJECT:
            label = primary_defect_label(insp)
            out[label] = out.get(label, 0) + 1
    return out


def recompute_batch_stats(batch: Batch, db: Session) -> Batch:
    """Rebuild the aggregate columns of a batch from its inspection rows (caller commits)."""
    inspections = valid_inspections(batch.id, db)
    batch.inspected_units = len(inspections)
    batch.passed_units = sum(1 for i in inspections if effective_status(i) == StatusEnum.PASS)
    batch.defect_units = sum(1 for i in inspections if effective_status(i) == StatusEnum.REJECT)
    batch.coverage_pct = (batch.inspected_units / max(1, batch.total_units)) * 100.0
    return batch


def pending_verification_count(batch_id: str, db: Session) -> int:
    return sum(1 for i in valid_inspections(batch_id, db) if needs_verification(i))
