"""
Batches API — Stage 6 & 7: Batch Management, Aggregation, and Owner Sign-Off Gate
Tracks produced vs. inspected units, honest coverage %, defect counts, and owner approval.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from datetime import datetime
from core.database import get_db
from core.models import Batch, Product, Inspection, Defect, Passport, StatusEnum
from core.stats import valid_inspections, defect_breakdown, pending_verification_count

router = APIRouter(prefix="/batches", tags=["Batches"])


class BatchCreate(BaseModel):
    batch_code: str = Field(..., example="QSA-1142")
    product_id: str
    manufacturer_name: str = Field(..., min_length=1, example="Sri Lakshmi Textiles")
    total_units: int = Field(..., gt=0, example=500)
    supervisor_name: str = Field(..., min_length=1, example="R. Kumar")
    supervisor_shift: str = Field(..., min_length=1, example="Shift B")
    owner_name: str = Field(..., min_length=1, example="S. Murthy")
    notes: Optional[str] = None


class OwnerApprovalRequest(BaseModel):
    owner_name: str = Field(..., min_length=1, example="S. Murthy")
    notes: Optional[str] = None


@router.get("/")
def list_batches(db: Session = Depends(get_db)):
    batches = db.query(Batch).order_by(Batch.created_at.desc()).all()
    results = []
    for b in batches:
        prod_name = b.product.name if b.product else "Textile Spec"
        results.append({
            "id": b.id,
            "batch_code": b.batch_code,
            "manufacturer_name": b.manufacturer_name,
            "product_id": b.product_id,
            "product_name": prod_name,
            "total_units": b.total_units,
            "inspected_units": b.inspected_units,
            "passed_units": b.passed_units,
            "defect_units": b.defect_units,
            "not_inspected": max(0, b.total_units - b.inspected_units),
            "pending_verification": pending_verification_count(b.id, db),
            "coverage_pct": round(b.coverage_pct, 1),
            "status": b.status,
            "supervisor_name": b.supervisor_name,
            "supervisor_shift": b.supervisor_shift,
            "owner_approved": b.owner_approved,
            "owner_approved_at": b.owner_approved_at.isoformat() if b.owner_approved_at else None,
            "has_passport": b.passport is not None,
            "created_at": b.created_at.isoformat()
        })
    return results


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_batch(payload: BatchCreate, db: Session = Depends(get_db)):
    existing = db.query(Batch).filter(Batch.batch_code == payload.batch_code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Batch code already exists")

    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    batch = Batch(
        batch_code=payload.batch_code,
        product_id=payload.product_id,
        manufacturer_name=payload.manufacturer_name,
        total_units=payload.total_units,
        supervisor_name=payload.supervisor_name,
        supervisor_shift=payload.supervisor_shift,
        owner_name=payload.owner_name,
        notes=payload.notes,
        status=StatusEnum.PENDING
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return {"message": "Batch registered successfully", "batch_id": batch.id, "batch_code": batch.batch_code}


@router.get("/{batch_id}")
def get_batch_details(batch_id: str, db: Session = Depends(get_db)):
    batch = db.query(Batch).filter((Batch.id == batch_id) | (Batch.batch_code == batch_id)).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    # Defective UNITS by primary defect type (sums to defect_units); photographs = real evidence only
    inspections = valid_inspections(batch.id, db)
    defect_counts = defect_breakdown(inspections)
    inspections_count = sum(1 for i in inspections if i.image_url)

    return {
        "id": batch.id,
        "batch_code": batch.batch_code,
        "manufacturer_name": batch.manufacturer_name,
        "product": {
            "id": batch.product.id,
            "name": batch.product.name,
            "spec_version": batch.product.spec_version,
            "gsm": batch.product.gsm
        } if batch.product else None,
        "total_units": batch.total_units,
        "inspected_units": batch.inspected_units,
        "passed_units": batch.passed_units,
        "defect_units": batch.defect_units,
        "not_inspected": max(0, batch.total_units - batch.inspected_units),
        "pending_verification": pending_verification_count(batch.id, db),
        "coverage_pct": round(batch.coverage_pct, 1),
        "status": batch.status,
        "supervisor_name": batch.supervisor_name,
        "supervisor_shift": batch.supervisor_shift,
        "owner_name": batch.owner_name,
        "owner_approved": batch.owner_approved,
        "owner_approved_at": batch.owner_approved_at.isoformat() if batch.owner_approved_at else None,
        "defect_breakdown": defect_counts,
        "photographs_on_record": inspections_count,
        "passport_issued": batch.passport is not None,
        "passport_code": batch.passport.passport_code if batch.passport else None
    }


@router.post("/{batch_id}/owner-approve")
def owner_signoff(batch_id: str, payload: OwnerApprovalRequest, db: Session = Depends(get_db)):
    """
    Stage 7: Owner Approval Gate (Slide 6 & 10)
    The system proposes — the owner decides and signs off.
    Enforces honest reporting: uninspected units are never marked as passed.
    """
    batch = db.query(Batch).filter((Batch.id == batch_id) | (Batch.batch_code == batch_id)).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    if batch.owner_approved:
        return {"message": "Batch is already approved", "batch_code": batch.batch_code}

    if batch.inspected_units == 0:
        raise HTTPException(status_code=409, detail="No inspections recorded; nothing to approve.")
    pending = pending_verification_count(batch.id, db)
    if pending:
        raise HTTPException(
            status_code=409,
            detail=f"{pending} REVIEW/REJECT capture(s) still await supervisor verification. Resolve them before owner approval.",
        )

    batch.owner_approved = True
    batch.owner_name = payload.owner_name
    batch.owner_approved_at = datetime.utcnow()
    batch.status = StatusEnum.PASS if batch.defect_units < (batch.inspected_units * 0.08) else StatusEnum.REVIEW

    db.commit()
    db.refresh(batch)

    # Automatically generate or update Digital Quality Passport!
    from api.passport import generate_passport_for_batch
    passport = generate_passport_for_batch(batch, db)

    return {
        "message": "Owner approval successfully recorded",
        "batch_code": batch.batch_code,
        "approved_by": batch.owner_name,
        "approved_at": batch.owner_approved_at.isoformat(),
        "passport_code": passport.passport_code,
        "qr_code_url": passport.qr_code_url
    }
