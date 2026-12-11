"""
Digital Quality Passport API — Slide 10: Buyer Scan & Verifiable Quality Evidence

A passport is issued only for an owner-approved batch. Its summary is built from the stored
inspection rows (core.stats) and sealed with an HMAC-SHA256 tamper signature. On every buyer
scan the summary is REBUILT from the live database and compared with the sealed signature, so
editing inspection records after approval is detected ("record changed since approval").

This is inspection evidence, not a statutory certificate.
"""
import hashlib
import hmac
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import qrcode
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from core.config import settings
from core.database import get_db
from core.models import Batch, Passport
from core.models import StatusEnum
from core.stats import valid_inspections, defect_breakdown, effective_status, pending_verification_count

router = APIRouter(prefix="/passport", tags=["Digital Quality Passport"])

PASSPORTS_DIR = Path(settings.PASSPORT_DIR)
PASSPORTS_DIR.mkdir(parents=True, exist_ok=True)

NOT_RECORDED = "Not recorded"
LEGAL_NOTE = ("Inspection evidence, not statutory certification. Records reflect what was actually "
              "inspected; uninspected units are never marked as passed.")


def calculate_tamper_signature(summary: Dict[str, Any]) -> str:
    """HMAC-SHA256 over the canonical JSON of the passport summary."""
    serialized = json.dumps(summary, sort_keys=True, default=str)
    return hmac.new(settings.PASSPORT_SECRET.encode(), serialized.encode(), hashlib.sha256).hexdigest()


def build_passport_summary(batch: Batch, db: Session) -> Dict[str, Any]:
    """Deterministic snapshot of the batch record, derived entirely from stored rows."""
    inspections = valid_inspections(batch.id, db)
    verified_times = [i.verified_at for i in inspections if i.verified_at]
    unit_breakdown = defect_breakdown(inspections)
    # Counts come straight from the inspection rows (not the cached batch columns), so editing
    # the rows after approval changes the rebuilt summary and breaks the signature.
    passed = sum(1 for i in inspections if effective_status(i) == StatusEnum.PASS)
    defects = sum(1 for i in inspections if effective_status(i) == StatusEnum.REJECT)
    return {
        "batch_code": batch.batch_code,
        "manufacturer": batch.manufacturer_name or NOT_RECORDED,
        "product_name": batch.product.name if batch.product else NOT_RECORDED,
        "gsm": batch.product.gsm if batch.product else None,
        "spec_version": batch.product.spec_version if batch.product else NOT_RECORDED,
        "produced_units": batch.total_units,
        "inspected_units": len(inspections),
        "passed_units": passed,
        "defects_found": defects,
        "not_inspected_units": max(0, batch.total_units - len(inspections)),
        "coverage_percentage": round(len(inspections) / max(1, batch.total_units) * 100.0, 1),
        "defect_breakdown": unit_breakdown,
        "photographs_count": sum(1 for i in inspections if i.image_url),
        "detector_models": sorted({i.model_used for i in inspections if i.model_used}),
        "supervisor": {
            "name": batch.supervisor_name or NOT_RECORDED,
            "shift": batch.supervisor_shift or NOT_RECORDED,
            "last_verification_at": max(verified_times).isoformat() if verified_times else None,
        },
        "owner": {
            "name": batch.owner_name or NOT_RECORDED,
            "approved": bool(batch.owner_approved),
            "approved_at": batch.owner_approved_at.isoformat() if batch.owner_approved_at else None,
        },
        "disclaimer": LEGAL_NOTE,
    }


def generate_passport_for_batch(batch: Batch, db: Session) -> Passport:
    """Issue (or re-issue) the passport. Only allowed once the owner has approved the batch."""
    if not batch.owner_approved:
        raise ValueError("A passport can only be issued after owner approval")

    summary = build_passport_summary(batch, db)
    signature = calculate_tamper_signature(summary)

    # QR opens the buyer verification page of this edge station / portal.
    qr_content = f"{settings.BASE_URL}/?verify={batch.batch_code}"
    qr_filename = f"qr_{batch.batch_code}.png"
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
    qr.add_data(qr_content)
    qr.make(fit=True)
    qr.make_image(fill_color="#3D2B1F", back_color="#FAF8F5").save(str(PASSPORTS_DIR / qr_filename))

    passport = db.query(Passport).filter(Passport.batch_id == batch.id).first()
    if not passport:
        passport = Passport(batch_id=batch.id, passport_code=f"QSA-PASS-{batch.batch_code}", is_valid=True)
        db.add(passport)
    passport.qr_code_url = f"/passports/{qr_filename}"
    passport.digital_signature = signature
    passport.summary = summary
    db.commit()
    db.refresh(passport)
    return passport


@router.get("/verify/{identifier}")
def verify_passport(identifier: str, db: Session = Depends(get_db)):
    """
    Public buyer verification endpoint. `verified` is True only when the batch is owner-approved,
    a passport exists, and the live inspection records still match the sealed signature.
    """
    batch = db.query(Batch).filter((Batch.batch_code == identifier) | (Batch.id == identifier)).first()
    passport = None
    if batch:
        passport = db.query(Passport).filter(Passport.batch_id == batch.id).first()
    else:
        passport = db.query(Passport).filter(Passport.passport_code == identifier).first()
        if passport:
            batch = passport.batch
    if not batch:
        raise HTTPException(status_code=404, detail="Batch or Passport not found")

    if not passport and batch.owner_approved:
        passport = generate_passport_for_batch(batch, db)

    # Rebuild from live records and compare with the sealed signature.
    live_summary = build_passport_summary(batch, db)
    signature_valid = bool(passport) and hmac.compare_digest(
        calculate_tamper_signature(live_summary), passport.digital_signature or "")
    verified = bool(passport) and batch.owner_approved and signature_valid

    # Show what was sealed at approval; for an unapproved batch show the live provisional record.
    summary = passport.summary if passport else live_summary

    inspections = valid_inspections(batch.id, db)
    sample_photos = [{
        "unit_seq": i.unit_sequence,
        "triage": (i.human_verdict if i.human_verified and i.human_verdict else i.triage_status),
        "ai_triage": i.triage_status,
        "human_verified": i.human_verified,
        "anomaly_score": i.anomaly_score,
        "thumbnail_url": f"/uploads/{i.image_url}" if i.image_url else None,
        "bbox_url": f"/uploads/{i.bbox_url}" if i.bbox_url else None,
    } for i in inspections[:8]]

    sup, own = summary["supervisor"], summary["owner"]
    if verified:
        status_text = "VERIFIED RECORD"
    elif passport and not signature_valid:
        status_text = "RECORD CHANGED SINCE APPROVAL"
    else:
        status_text = "PROVISIONAL — NOT YET OWNER APPROVED"

    return {
        "status": "SUCCESS",
        "verified": verified,
        "verification_status": status_text,
        "passport_code": passport.passport_code if passport else f"PROVISIONAL-{batch.batch_code}",
        "batch_code": batch.batch_code,
        "manufacturer": summary["manufacturer"],
        "product": {
            "name": summary["product_name"],
            "spec_version": summary["spec_version"],
            "gsm": summary["gsm"],
        },
        "inspection_metrics": {
            "total_produced": summary["produced_units"],
            "total_inspected": summary["inspected_units"],
            "honest_coverage_pct": summary["coverage_percentage"],
            "passed_units": summary["passed_units"],
            "defects_found": summary["defects_found"],
            "uninspected_units": summary["not_inspected_units"],
            "pending_verification": pending_verification_count(batch.id, db),
            "honest_reporting_notice": "Uninspected units are never reported as passed.",
        },
        "defect_breakdown": summary["defect_breakdown"],
        "detector_models": summary["detector_models"],
        "evidence": {
            "photographs_on_record": summary["photographs_count"],
            "sample_photos": sample_photos,
        },
        "signatures": {
            "supervisor": {
                "name": sup["name"],
                "shift": sup["shift"],
                "last_verification_at": sup["last_verification_at"],
                "signed": sup["last_verification_at"] is not None,
            },
            "owner": {
                "name": own["name"],
                "status": "OWNER APPROVED" if own["approved"] else "PENDING APPROVAL",
                "signed": own["approved"],
                "approved_at": own["approved_at"],
            },
            "cryptographic_hash": passport.digital_signature if passport else None,
            "signature_valid": signature_valid,
        },
        "qr_code_url": passport.qr_code_url if passport else None,
        "legal_boundary": LEGAL_NOTE,
    }


@router.get("/qr/{batch_code}")
def get_qr_image(batch_code: str, db: Session = Depends(get_db)):
    """Serve the QR code PNG (only exists for owner-approved batches)."""
    batch = db.query(Batch).filter(Batch.batch_code == batch_code).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if not batch.owner_approved:
        raise HTTPException(status_code=409, detail="QR is issued only after owner approval")
    filepath = PASSPORTS_DIR / f"qr_{batch_code}.png"
    if not filepath.exists():
        generate_passport_for_batch(batch, db)
    return FileResponse(str(filepath), media_type="image/png")
