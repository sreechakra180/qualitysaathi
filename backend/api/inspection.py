"""
Inspection API — Stages 2 to 5: Image Capture, Quality Gate, AI Anomaly Inspection, and Human Verification Gate
Implements OpenCV quality filters, classical-CV anomaly scoring, heatmap & bounding box overlays,
and instant synthetic textile sample generation for zero-friction hackathon evaluation.
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import numpy as np
import cv2
import base64
from pathlib import Path
from datetime import datetime

from core.database import get_db
from core.models import Batch, Inspection, Defect, StatusEnum
from core.config import settings
from ai.pipeline import InspectionPipeline, SyntheticFabricGenerator
from core.inspection_service import record_inspection, apply_human_verdict

router = APIRouter(prefix="/inspection", tags=["Inspection"])

pipeline = InspectionPipeline(storage_dir=settings.UPLOAD_DIR)

SEALED_MSG = "This batch is owner-approved and sealed. Start or select an open batch."


def _ensure_open(batch) -> None:
    if batch is not None and batch.owner_approved:
        raise HTTPException(status_code=409, detail=SEALED_MSG)


class HumanVerifyRequest(BaseModel):
    verdict: StatusEnum = Field(..., example="PASS")
    supervisor_name: str = Field(..., min_length=1, example="R. Kumar")
    notes: Optional[str] = None
    defect_type: Optional[str] = Field(default=None, example="hole")  # supervisor-confirmed defect type


@router.get("/model-info")
def model_info():
    """What the detector was trained on. Shown to supervisors and buyers so claims stay honest."""
    return {
        "detector": pipeline.model.meta.get("tag"),
        "trained_on": pipeline.model.meta.get("trained_on"),
        "n_reference_images": pipeline.model.meta.get("n_reference_images"),
        "n_bank_patches": pipeline.model.meta.get("n_bank_patches"),
        "backbone": pipeline.model.meta.get("backbone"),
        "calibrated_threshold": pipeline.model.meta.get("tau"),
        "note": "Learns from defect-free images only. Accuracy on real fabric must be measured on real photos.",
    }


@router.post("/upload")
async def inspect_uploaded_image(
    batch_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Stages 2-4: Process an uploaded line photograph.
    Runs Image Quality Gate -> Preprocessing -> classical-CV anomaly baseline.
    """
    batch = db.query(Batch).filter((Batch.id == batch_id) | (Batch.batch_code == batch_id)).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    _ensure_open(batch)

    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image file format")

    inspection, result = record_inspection(db, pipeline, batch, image)

    return {
        "inspection_id": inspection.id,
        "unit_sequence": inspection.unit_sequence,
        "quality_gate": {
            "passed": result.quality_gate.passed,
            "blur_score": result.quality_gate.blur_score,
            "brightness_score": result.quality_gate.brightness_score,
            "rejection_reason": result.quality_gate.rejection_reason
        },
        "triage_status": result.triage,
        "anomaly_score": result.anomaly_score,
        "defects_detected": len(result.defect_regions),
        "defect_regions": [r.to_dict() for r in result.defect_regions],
        "image_url": f"/uploads/{result.image_filename}" if result.image_filename else None,
        "heatmap_url": f"/uploads/{result.heatmap_filename}" if result.heatmap_filename else None,
        "bbox_url": f"/uploads/{result.bbox_filename}" if result.bbox_filename else None,
        "batch_stats": {
            "batch_code": batch.batch_code,
            "inspected_units": batch.inspected_units,
            "total_units": batch.total_units,
            "coverage_pct": round(batch.coverage_pct, 1),
            "passed_units": batch.passed_units,
            "defect_units": batch.defect_units
        }
    }


@router.post("/simulate-capture")
def simulate_shopfloor_capture(
    batch_id: str = Query(..., description="Batch code or ID"),
    preset: str = Query("clean", regex="^(clean|hole|stain|broken_thread|weave_anomaly|blurry|dark)$"),
    db: Session = Depends(get_db)
):
    """
    Hackathon Test Generator: Instantly generates a realistic shop-floor textile capture!
    Presets:
    - 'clean': Defect-free woven fabric (PASS)
    - 'hole': Puncture/tear defect (REJECT)
    - 'stain': Machine oil / rust spot (REVIEW/REJECT)
    - 'broken_thread': Warp/weft break (REVIEW/REJECT)
    - 'weave_anomaly': Subtle density variance (REVIEW)
    - 'blurry': Fails image quality gate
    - 'dark': Fails illumination check
    """
    batch = db.query(Batch).filter((Batch.id == batch_id) | (Batch.batch_code == batch_id)).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    _ensure_open(batch)
    is_blurry = (preset == "blurry")
    is_dark = (preset == "dark")
    defect = None if preset in ("clean", "blurry", "dark") else preset

    sample_img = SyntheticFabricGenerator.create_sample(defect_type=defect, blur=is_blurry, dark=is_dark)
    inspection, result = record_inspection(db, pipeline, batch, sample_img)

    return {
        "status": "SUCCESS",
        "preset_used": preset,
        "inspection_id": inspection.id,
        "unit_sequence": inspection.unit_sequence,
        "quality_gate": {
            "passed": result.quality_gate.passed,
            "blur_score": result.quality_gate.blur_score,
            "brightness_score": result.quality_gate.brightness_score,
            "rejection_reason": result.quality_gate.rejection_reason
        },
        "triage_status": result.triage,
        "anomaly_score": result.anomaly_score,
        "defect_regions": [r.to_dict() for r in result.defect_regions],
        "image_url": f"/uploads/{result.image_filename}" if result.image_filename else None,
        "heatmap_url": f"/uploads/{result.heatmap_filename}" if result.heatmap_filename else None,
        "bbox_url": f"/uploads/{result.bbox_filename}" if result.bbox_filename else None,
        "batch_stats": {
            "batch_code": batch.batch_code,
            "inspected_units": batch.inspected_units,
            "total_units": batch.total_units,
            "coverage_pct": round(batch.coverage_pct, 1),
            "passed_units": batch.passed_units,
            "defect_units": batch.defect_units
        }
    }


@router.post("/{inspection_id}/verify")
def human_verify_inspection(
    inspection_id: str,
    payload: HumanVerifyRequest,
    db: Session = Depends(get_db)
):
    """
    Stage 5: Human Verification Gate (Slide 6 & 8)
    The system proposes — the supervisor decides.
    Supervisor verifies YELLOW / uncertain cases, and overrides if appropriate.
    """
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")

    _ensure_open(inspection.batch)
    if not inspection.quality_gate_pass:
        raise HTTPException(status_code=400, detail="This capture failed the image-quality gate; retake it instead of verifying.")
    if payload.verdict == StatusEnum.PENDING:
        raise HTTPException(status_code=400, detail="Verdict must be PASS, REVIEW or REJECT")

    apply_human_verdict(db, inspection, payload.verdict, payload.supervisor_name,
                        payload.notes, datetime.utcnow(), payload.defect_type)
    db.commit()

    return {
        "message": "Human verification recorded successfully",
        "inspection_id": inspection.id,
        "verdict": inspection.human_verdict,
        "verified_by": inspection.verified_by,
        "verified_at": inspection.verified_at.isoformat()
    }


@router.get("/batch/{batch_id}")
def list_batch_inspections(
    batch_id: str,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    batch = db.query(Batch).filter((Batch.id == batch_id) | (Batch.batch_code == batch_id)).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    inspections = db.query(Inspection).filter(
        Inspection.batch_id == batch.id
    ).order_by(Inspection.unit_sequence.desc()).limit(limit).all()

    return [
        {
            "id": i.id,
            "unit_sequence": i.unit_sequence,
            "triage_status": i.triage_status,
            "anomaly_score": i.anomaly_score,
            "quality_gate_pass": i.quality_gate_pass,
            "human_verified": i.human_verified,
            "human_verdict": i.human_verdict,
            "defect_regions": i.defect_regions,
            "image_url": f"/uploads/{i.image_url}" if i.image_url else None,
            "heatmap_url": f"/uploads/{i.heatmap_url}" if i.heatmap_url else None,
            "bbox_url": f"/uploads/{i.bbox_url}" if i.bbox_url else None,
            "created_at": i.created_at.isoformat()
        }
        for i in inspections
    ]
