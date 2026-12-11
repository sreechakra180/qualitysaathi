"""
Video Inspection API — Automated Continuous Conveyor & Loom Stream Inspection
Provides real-time frame sampling, anomaly tracking across moving rolls,
annotated video rendering, and timeline scrubbing for defect inspection.
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from pathlib import Path
import shutil
import uuid

from core.database import get_db
from core.models import Batch, Inspection, Defect, StatusEnum
from core.config import settings
from ai.video_processor import VideoInspectionProcessor

router = APIRouter(prefix="/inspection/video", tags=["Video Inspection"])

processor = VideoInspectionProcessor(uploads_dir=settings.UPLOAD_DIR)
VIDEOS_DIR = Path(settings.UPLOAD_DIR) / "videos"


class AnalyzeSampleRequest(BaseModel):
    sample_filename: str = Field(..., example="conveyor_continuous_inspection.mp4")
    batch_code: Optional[str] = "QSA-1142"
    sample_fps: Optional[float] = 3.0


SAMPLE_CATALOG = [
    {
        "id": "qualitysaathi_launch_video.mp4",
        "title": "🏆 Official Launch Pitch Video (/brag · Full Narration & Soundtrack)",
        "description": "Broadcast-grade 42-second launch showcase: Spoken voiceover narration, Problem 4.2 bottleneck, edge AI architecture, live continuous conveyor scanning, and QR Digital Quality Passport with soundtrack and SFX.",
        "category": "launch_pitch",
        "duration_estimate": "42s",
        "tested_status": "Official Pitch Video (Full Audio)",
        "video_url": "/uploads/videos/qualitysaathi_launch_video.mp4"
    },
    {
        "id": "conveyor_continuous_inspection.mp4",
        "title": "Continuous Conveyor Roll (15s synthetic demo)",
        "description": "Moving cotton fabric roll passing under industrial line camera. Contains periodic flaws: clean fabric -> puncture hole -> clean -> machine oil stain -> broken yarn thread.",
        "category": "industrial_conveyor",
        "duration_estimate": "15s",
        "tested_status": "Synthetic Demo",
        "video_url": "/uploads/videos/conveyor_continuous_inspection.mp4"
    },
    {
        "id": "pattu_weaving_himachal_h264.mp4",
        "title": "Pattu Wool Weaving Loom (Himachal Pradesh)",
        "description": "Authentic traditional Himalayan wool handloom weaving recorded in Kullu district, Himachal Pradesh (Wikimedia Commons / CC-BY-SA).",
        "category": "traditional_handloom",
        "duration_estimate": "10s",
        "tested_status": "Field Recording",
        "video_url": "/uploads/videos/pattu_weaving_himachal_h264.mp4"
    },
    {
        "id": "tant_saree_weaving_bengal.mp4",
        "title": "Tant Saree Handloom Weaving (Nadia, West Bengal)",
        "description": "High-density cotton handloom weaving of authentic Tant sarees in Natun Phulia, West Bengal (Wikimedia Commons / CC-BY-SA).",
        "category": "fine_cotton_handloom",
        "duration_estimate": "12s",
        "tested_status": "Field Recording",
        "video_url": "/uploads/videos/tant_saree_weaving_bengal.mp4"
    }
]


@router.get("/samples")
def list_sample_videos():
    """List pre-loaded industrial and handloom video feeds ready for zero-latency testing."""
    available = []
    for item in SAMPLE_CATALOG:
        filepath = VIDEOS_DIR / item["id"]
        if filepath.exists():
            item_copy = item.copy()
            item_copy["file_size_mb"] = round(filepath.stat().st_size / (1024 * 1024), 2)
            available.append(item_copy)
    return available


@router.post("/analyze-sample")
def analyze_preloaded_sample(payload: AnalyzeSampleRequest):
    """
    Run the end-to-end video inspection pipeline on a preloaded sample video.
    Returns defect timeline, frame classifications, and an annotated video stream!
    """
    filepath = VIDEOS_DIR / payload.sample_filename
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="Sample video file not found on disk")

    try:
        report = processor.analyze_video(
            video_path=str(filepath),
            batch_code=payload.batch_code or "QSA-1142",
            sample_fps=payload.sample_fps or 3.0,
            generate_annotated_video=True
        )
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Video analysis failed: {str(e)}")


@router.post("/upload-and-analyze")
async def upload_and_analyze_video(
    file: UploadFile = File(...),
    batch_code: str = Form("QSA-1142"),
    sample_fps: float = Form(3.0)
):
    """
    Upload any user video (.mp4, .webm, .mov) and run continuous frame inspection.
    """
    ext = Path(file.filename).suffix or ".mp4"
    saved_filename = f"user_{uuid.uuid4().hex[:8]}_{Path(file.filename).stem}{ext}"
    saved_path = VIDEOS_DIR / saved_filename

    with open(str(saved_path), "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        report = processor.analyze_video(
            video_path=str(saved_path),
            batch_code=batch_code,
            sample_fps=sample_fps,
            generate_annotated_video=True
        )
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Video processing failed: {str(e)}")
