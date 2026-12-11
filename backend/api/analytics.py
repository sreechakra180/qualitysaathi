"""
Analytics API — Factory-Wide Quality Intelligence
Aggregates inspection KPIs, defect Pareto distributions, shift performance,
and coverage metrics for MSME owners and plant managers.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Any, List
from core.database import get_db
from core.models import Batch, Inspection, Defect, Product, StatusEnum
from core.stats import pending_verification_count

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def get_overview_kpis(db: Session = Depends(get_db)):
    """Top-level KPIs for the executive factory dashboard."""
    total_batches = db.query(Batch).count()
    total_produced = db.query(func.sum(Batch.total_units)).scalar() or 0
    total_inspected = db.query(func.sum(Batch.inspected_units)).scalar() or 0
    total_passed = db.query(func.sum(Batch.passed_units)).scalar() or 0
    total_defects = db.query(func.sum(Batch.defect_units)).scalar() or 0

    overall_coverage = (total_inspected / max(1, total_produced)) * 100.0
    defect_rate = (total_defects / max(1, total_inspected)) * 100.0

    approved_passports = db.query(Batch).filter(Batch.owner_approved == True).count()

    # Defect breakdown Pareto
    defect_rows = db.query(
        Defect.defect_type, func.count(Defect.id)
    ).filter(Defect.is_confirmed == True).group_by(Defect.defect_type).all()  # noqa: E712

    pareto = [
        {"defect_type": r[0], "count": r[1]}
        for r in sorted(defect_rows, key=lambda x: x[1], reverse=True)
    ]

    # Shift comparison
    shift_rows = db.query(
        Batch.supervisor_shift,
        func.count(Batch.id),
        func.sum(Batch.inspected_units),
        func.sum(Batch.defect_units)
    ).group_by(Batch.supervisor_shift).all()

    shifts = [
        {
            "shift": r[0] or "General",
            "batches": r[1],
            "inspected": r[2] or 0,
            "defects": r[3] or 0,
            "defect_rate": round(((r[3] or 0) / max(1, r[2] or 1)) * 100.0, 2)
        }
        for r in shift_rows
    ]

    # Recent batches timeline
    recent_batches = db.query(Batch).order_by(Batch.created_at.desc()).limit(8).all()
    batch_timeline = [
        {
            "batch_code": b.batch_code,
            "product": b.product.name if b.product else "Fabric",
            "coverage_pct": round(b.coverage_pct, 1),
            "defect_rate": round((b.defect_units / max(1, b.inspected_units)) * 100.0, 1),
            "approved": b.owner_approved,
            "created_at": b.created_at.strftime("%d %b %H:%M")
        }
        for b in reversed(recent_batches)
    ]

    return {
        "kpis": {
            "total_batches": total_batches,
            "total_produced": total_produced,
            "total_inspected": total_inspected,
            "total_passed": total_passed,
            "total_defects": total_defects,
            "overall_coverage_pct": round(overall_coverage, 1),
            "overall_defect_rate_pct": round(defect_rate, 2),
            "passports_issued": approved_passports,
            "pending_verification": sum(
                pending_verification_count(b.id, db) for b in db.query(Batch).all()
            ),
        },
        "defect_pareto": pareto,
        "shift_performance": shifts,
        "batch_timeline": batch_timeline
    }
