"""
Agents API — Slide 8: 3 Agentic AI Agents
1. Inspection Assistant: Guides workers, multilingual explanations (EN, KN, HI, TA, TE), specs.
2. Quality Analysis Agent: Mines historical batches, surfaces recurring defect patterns & process drift.
3. Documentation Agent: Assembles structured audit-ready batch records, completeness verification.
Plus: Interactive Bounded AI Chat for floor workers and management.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from pathlib import Path
import hashlib
import edge_tts

from core.database import get_db
from core.models import Batch, Inspection, Defect, AgentLog, StatusEnum
from core.config import settings
from ai.agents import inspection_assistant, quality_analysis_agent, documentation_agent

router = APIRouter(prefix="/agents", tags=["Agentic AI"])

AUDIO_DIR = Path(settings.UPLOAD_DIR) / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

VOICE_MAP = {
    "en": "en-IN-PrabhatNeural",
    "hi": "hi-IN-MadhurNeural",
    "kn": "kn-IN-GaganNeural",
    "ta": "ta-IN-ValluvarNeural",
    "te": "te-IN-MohanNeural"
}


class SpeakRequest(BaseModel):
    text: str = Field(..., example="No critical defects detected.")
    language: Optional[str] = "en"


class ExplainRequest(BaseModel):
    triage: str = Field(..., example="REVIEW")
    defect_regions: List[Dict[str, Any]] = Field(default_factory=list)
    language: str = Field(default="en", example="en")  # en, kn, hi, ta, te
    batch_id: Optional[str] = None


class AgentChatRequest(BaseModel):
    message: str = Field(..., example="What is the main cause of defects in batch QSA-1142?")
    batch_id: Optional[str] = "QSA-1142"
    agent_target: Optional[str] = "all"  # inspection, analysis, documentation, all


@router.get("/inspection-assistant/guide")
def get_capture_guide(language: str = Query("en", regex="^(en|kn|hi|ta|te)$")):
    """Inspection Assistant: Retrieves shop-floor capture rules in local language."""
    return inspection_assistant.guide_capture(language=language)


@router.post("/inspection-assistant/explain")
def explain_triage_result(payload: ExplainRequest, db: Session = Depends(get_db)):
    """Inspection Assistant: Explains flagged anomalies in plain local language."""
    return inspection_assistant.explain_result(
        triage=payload.triage,
        defect_regions=payload.defect_regions,
        language=payload.language,
        db=db,
        batch_id=payload.batch_id
    )


@router.get("/quality-analysis/trends")
def get_quality_trends(product_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Quality Analysis Agent: Mines stored inspection records for process drift and trends."""
    return quality_analysis_agent.analyse_batch_trends(db=db, product_id=product_id)


@router.get("/quality-analysis/recurring/{batch_id}")
def check_recurring_defects(batch_id: str, db: Session = Depends(get_db)):
    """Quality Analysis Agent: Flags recurring defect patterns from previous production runs."""
    batch = db.query(Batch).filter((Batch.id == batch_id) | (Batch.batch_code == batch_id)).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    return quality_analysis_agent.surface_recurring_defects(batch_id=batch.id, db=db)


@router.get("/documentation/report/{batch_id}")
def assemble_audit_report(batch_id: str, db: Session = Depends(get_db)):
    """Documentation Agent: Generates structured, tamper-evident batch report with honest coverage."""
    batch = db.query(Batch).filter((Batch.id == batch_id) | (Batch.batch_code == batch_id)).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    return documentation_agent.assemble_batch_report(batch_id=batch.id, db=db)


@router.get("/documentation/audit-readiness/{batch_id}")
def check_audit_readiness(batch_id: str, db: Session = Depends(get_db)):
    """Documentation Agent: Validates whether batch is ready for owner sign-off and buyer passport."""
    batch = db.query(Batch).filter((Batch.id == batch_id) | (Batch.batch_code == batch_id)).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    return documentation_agent.check_missing_records(batch_id=batch.id, db=db)


@router.post("/chat")
def chat_with_agents(payload: AgentChatRequest, db: Session = Depends(get_db)):
    """
    Interactive AI Copilot for Shop-Floor & Owner
    Dispatches queries to the 3 bounded agents backed by live DB records.
    Bounded by design: never hallucinates certifications, references stored evidence.
    """
    user_msg = payload.message.lower()
    batch = None
    if payload.batch_id:
        batch = db.query(Batch).filter(
            (Batch.id == payload.batch_id) | (Batch.batch_code == payload.batch_id)
        ).first()

    # Determine which agent responds
    if any(k in user_msg for k in ["how to", "camera", "light", "hold", "blur", "position", "guide", "rule"]):
        guide = inspection_assistant.guide_capture("en")
        response = {
            "agent": "Inspection Assistant",
            "reply": f"📸 **Inspection Guide:** Ensure camera is 30-50cm from the fabric under uniform illumination. {guide['message']}",
            "checklist": guide["checklist"],
            "recommendation": "Use high-CRI lighting lamps to prevent shadow artifacts."
        }
    elif any(k in user_msg for k in ["trend", "pattern", "recurring", "drift", "why", "cause", "defect", "broken", "hole", "stain"]):
        trends = quality_analysis_agent.analyse_batch_trends(db)
        rec = quality_analysis_agent.surface_recurring_defects(batch.id, db) if batch else {}
        response = {
            "agent": "Quality Analysis Agent",
            "reply": f"📊 **Defect Pattern Intelligence:** Analyzed recent batches. Average defect rate is {trends.get('avg_defect_rate_pct', 0)}%. "
                     f"Top recurring defect: {trends['top_defects'][0]['type'] if trends.get('top_defects') else 'none recorded'}. "
                     f"Recent trend is **{trends.get('defect_trend', 'stable')}**.",
            "insights": trends.get("insights", []),
            "recommendation": (
                f"'{trends['top_defects'][0]['type']}' is the most frequent confirmed defect in stored records. "
                "Check the production step that most often causes it; the system only reports what the records show."
                if trends.get("top_defects") else "No confirmed defects in stored records yet."
            )
        }
    elif any(k in user_msg for k in ["passport", "report", "approve", "buyer", "ready", "export", "sign", "audit", "coverage"]):
        rep = documentation_agent.assemble_batch_report(batch.id, db) if batch else {}
        status_msg = "✅ **Ready for Owner Approval**" if rep.get("ready_for_approval") else "⚠️ **Action Required**"
        response = {
            "agent": "Documentation Agent",
            "reply": f"{status_msg} for Batch {batch.batch_code if batch else 'Current'}. "
                     f"Coverage is **{batch.coverage_pct if batch else 0:.1f}%** ({batch.inspected_units if batch else 0}/{batch.total_units if batch else 0} units). "
                     f"Owner approval status: **{'APPROVED' if batch and batch.owner_approved else 'PENDING'}**.",
            "completeness_gaps": rep.get("completeness_gaps", []),
            "recommendation": "Once approved by owner, the tamper-evident Digital Quality Passport is instantly generated for buyers."
        }
    else:
        # General response synthesis
        response = {
            "agent": "QualitySaathi AI Orchestrator",
            "reply": f"Hello! I am your QualitySaathi AI agent on the factory floor. I can guide line workers on image capture, analyze recurring fabric defect trends, or assemble verifiable batch documentation for export buyers.",
            "suggested_questions": [
                "What is the defect trend across our last 10 batches?",
                "Is batch QSA-1142 ready for owner sign-off?",
                "How do I prevent image blur on high-speed lines?"
            ]
        }

    return response


@router.post("/speak")
async def generate_speech_audio(payload: SpeakRequest):
    """
    Synthesize shopfloor worker speech audio in Kannada, Hindi, Tamil, Telugu, or English.
    Returns the URL to the static audio file for instant browser playback.
    """
    clean_text = payload.text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    lang = payload.language if payload.language in VOICE_MAP else "en"
    voice = VOICE_MAP[lang]

    # Generate unique cache hash based on voice and text
    text_hash = hashlib.md5(f"{voice}:{clean_text}".encode("utf-8")).hexdigest()
    filename = f"tts_{lang}_{text_hash[:12]}.mp3"
    filepath = AUDIO_DIR / filename

    if not filepath.exists():
        try:
            communicate = edge_tts.Communicate(clean_text, voice)
            await communicate.save(str(filepath))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Speech synthesis error: {str(e)}")

    return {
        "audio_url": f"/uploads/audio/{filename}",
        "language": lang,
        "voice": voice,
        "text": clean_text
    }
