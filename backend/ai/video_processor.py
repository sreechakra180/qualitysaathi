"""
Video Processing & Defect Tracking Engine
Performs frame-by-frame or sampled continuous inspection of video streams,
detects moving textile flaws, extracts bounding boxes and generates an annotated output video.
"""
import os
import cv2
import uuid
import subprocess
import logging
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

from ai.pipeline import InspectionPipeline, ImageQualityGate, Visualizer
from core.config import settings


class VideoInspectionProcessor:
    def __init__(self, uploads_dir: str):
        self.uploads_dir = Path(uploads_dir)
        self.videos_dir = self.uploads_dir / "videos"
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.pipeline = InspectionPipeline(storage_dir=str(self.uploads_dir))

    def analyze_video(
        self,
        video_path: str,
        batch_code: str = "QSA-1142",
        sample_fps: float = 3.0,
        generate_annotated_video: bool = True
    ) -> Dict[str, Any]:
        """
        Analyzes video stream:
        - Samples frames at `sample_fps`
        - Evaluates Image Quality Gate + anomaly scoring
        - Extracts localized bounding boxes
        - Produces timeline of events
        - Optionally writes an annotated output MP4 video with real-time HUD overlays
        """
        vpath = Path(video_path)
        if not vpath.exists():
            raise FileNotFoundError(f"Video file not found at {video_path}")

        cap = cv2.VideoCapture(str(vpath))
        if not cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        src_fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
        duration_sec = total_frames / max(src_fps, 1.0)

        # Calculate frame step for sampling
        frame_step = max(1, int(src_fps / sample_fps))

        run_id = uuid.uuid4().hex[:8]
        annotated_video_filename = f"annotated_{run_id}_{vpath.stem}.mp4"
        annotated_video_path = self.videos_dir / annotated_video_filename

        video_writer = None
        if generate_annotated_video:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            video_writer = cv2.VideoWriter(
                str(annotated_video_path),
                fourcc,
                sample_fps,
                (width, height)
            )

        frame_idx = 0
        sampled_events = []
        triage_counts = {"PASS": 0, "REVIEW": 0, "REJECT": 0}
        defect_breakdown = {}

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % frame_step == 0:
                current_timestamp = frame_idx / src_fps
                unit_seq = len(sampled_events) + 1

                # Run frame through Inspection Pipeline
                result = self.pipeline.process_image(frame, batch_code, unit_seq)

                triage_counts[result.triage] += 1
                for label, cnt in result.defect_breakdown.items():
                    defect_breakdown[label] = defect_breakdown.get(label, 0) + cnt

                event = {
                    "event_id": f"{run_id}_f{frame_idx}",
                    "frame_index": frame_idx,
                    "timestamp_sec": round(current_timestamp, 2),
                    "timestamp_formatted": f"{int(current_timestamp // 60):02d}:{current_timestamp % 60:04.1f}",
                    "triage_status": result.triage,
                    "anomaly_score": result.anomaly_score,
                    "quality_gate_passed": result.quality_gate.passed,
                    "blur_score": result.quality_gate.blur_score,
                    "brightness_score": result.quality_gate.brightness_score,
                    "defects_detected": len(result.defect_regions),
                    "defect_regions": [r.to_dict() for r in result.defect_regions],
                    "thumbnail_url": f"/uploads/{result.image_filename}" if result.image_filename else None,
                    "heatmap_url": f"/uploads/{result.heatmap_filename}" if result.heatmap_filename else None,
                    "bbox_url": f"/uploads/{result.bbox_filename}" if result.bbox_filename else None
                }
                sampled_events.append(event)

                # Render frame for annotated video with Industrial HUD
                if video_writer:
                    annotated_frame = frame.copy()
                    
                    # Draw detected bounding boxes
                    for r in result.defect_regions:
                        color = (40, 40, 220) if r.confidence > 0.75 else (30, 160, 240)
                        cv2.rectangle(annotated_frame, (r.x, r.y), (r.x + r.w, r.y + r.h), color, 2)
                        tag = f"{r.label.upper()}: {int(r.confidence * 100)}%"
                        cv2.putText(annotated_frame, tag, (r.x, max(18, r.y - 6)),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)

                    # Top HUD Banner: QualitySaathi Edge Stream Telemetry
                    cv2.rectangle(annotated_frame, (0, 0), (width, 36), (20, 20, 25), -1)
                    
                    # Timestamp & Frame text
                    hud_text = f"T: {event['timestamp_formatted']} | FRAME: #{frame_idx} | BATCH: {batch_code}"
                    cv2.putText(annotated_frame, hud_text, (10, 22),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (240, 230, 220), 1, cv2.LINE_AA)

                    # Triage Pill on Top Right
                    status_color = (45, 120, 55) if result.triage == "PASS" else (
                        (30, 140, 230) if result.triage == "REVIEW" else (30, 30, 210)
                    )
                    triage_tag = f"TRIAGE: {result.triage} ({int(result.anomaly_score * 100)}%)"
                    (tw, _), _ = cv2.getTextSize(triage_tag, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                    cv2.rectangle(annotated_frame, (width - tw - 24, 6), (width - 8, 30), status_color, -1)
                    cv2.putText(annotated_frame, triage_tag, (width - tw - 16, 22),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

                    video_writer.write(annotated_frame)

            frame_idx += 1

        cap.release()
        if video_writer:
            video_writer.release()
            # Transcode annotated output to browser-native H.264
            try:
                temp_ann = self.videos_dir / f"raw_{annotated_video_filename}"
                if annotated_video_path.exists():
                    annotated_video_path.rename(temp_ann)
                    subprocess.run([
                        "ffmpeg", "-y", "-i", str(temp_ann),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(annotated_video_path)
                    ], check=True, capture_output=True)
                    if temp_ann.exists():
                        temp_ann.unlink()
            except Exception as fe:
                print(f"[WARN] ffmpeg transcode note: {fe}")

        # Compute summary percentages
        total_samples = max(1, len(sampled_events))
        pass_pct = round((triage_counts["PASS"] / total_samples) * 100.0, 1)
        defect_pct = round((triage_counts["REJECT"] / total_samples) * 100.0, 1)
        review_pct = round((triage_counts["REVIEW"] / total_samples) * 100.0, 1)

        # Flag major defect timecodes for fast scrubbing
        critical_moments = [
            e for e in sampled_events if e["triage_status"] in ("REVIEW", "REJECT")
        ]

        return {
            "status": "SUCCESS",
            "video_metadata": {
                "filename": vpath.name,
                "duration_seconds": round(duration_sec, 2),
                "resolution": f"{width}x{height}",
                "source_fps": round(src_fps, 2),
                "total_source_frames": total_frames,
                "sampled_frames_analyzed": len(sampled_events),
                "sampling_rate_fps": sample_fps
            },
            "inspection_summary": {
                "batch_code": batch_code,
                "overall_status": "REJECT" if defect_pct > 15.0 else ("REVIEW" if review_pct > 20.0 else "PASS"),
                "pass_percentage": pass_pct,
                "review_percentage": review_pct,
                "defect_percentage": defect_pct,
                "triage_counts": triage_counts,
                "defect_breakdown": defect_breakdown,
                "critical_defect_events_count": len(critical_moments)
            },
            "critical_defect_moments": critical_moments,
            "timeline_events": sampled_events,
            "annotated_video_url": f"/uploads/videos/{annotated_video_filename}" if generate_annotated_video else None,
            "raw_video_url": f"/uploads/videos/{vpath.name}"
        }
