"""
QualitySaathi AI — 3 Agentic AI Agents
1. Inspection Assistant — guides workers, retrieves specs, explains in local language
2. Quality Analysis Agent — mines records for defect patterns and batch drift
3. Documentation Agent — assembles batch reports, flags gaps, requests owner approval

All agents are BOUNDED BY DESIGN:
- Bounded tools & permissions
- Traceable, logged actions
- LLM never certifies a product
- Records reflect actual inspections
"""
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from core.models import Batch, Inspection, Defect, AgentLog, StatusEnum

logger = logging.getLogger(__name__)


def _log_agent_action(
    db: Session,
    agent_name: str,
    action: str,
    batch_id: Optional[str],
    input_data: dict,
    output_data: dict,
):
    log = AgentLog(
        agent_name=agent_name,
        action=action,
        batch_id=batch_id,
        input_data=input_data,
        output_data=output_data,
    )
    db.add(log)
    db.commit()


# ─────────────────────────────────────────────────────────────────
# AGENT 1: INSPECTION ASSISTANT
# ─────────────────────────────────────────────────────────────────

class InspectionAssistant:
    """
    Guides the worker through the capture process.
    Retrieves approved specifications.
    Explains flagged regions in plain language.
    NEVER makes final quality decisions — always defers to human supervisor.
    """

    NAME = "inspection_assistant"

    LANGUAGE_TEMPLATES = {
        "en": {
            "PASS": "✅ No defects detected. This unit looks good.",
            "REVIEW": "⚠️ Suspicious region found at {locations}. Please have supervisor verify.",
            "REJECT": "❌ Defect detected at {locations}. This unit needs manual inspection.",
            "quality_fail": "🔄 Image quality issue: {reason}. Please retake the photo.",
            "capture_guide": "Hold the camera steady, ensure good lighting, and capture the full fabric surface.",
        },
        "kn": {  # Kannada
            "PASS": "✅ ಯಾವುದೇ ದೋಷಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಈ ಘಟಕ ಉತ್ತಮವಾಗಿದೆ.",
            "REVIEW": "⚠️ {locations} ನಲ್ಲಿ ಅನುಮಾನಾಸ್ಪದ ಪ್ರದೇಶ ಕಂಡುಬಂದಿದೆ. ಮೇಲ್ವಿಚಾರಕರಿಂದ ಪರಿಶೀಲಿಸಿ.",
            "REJECT": "❌ {locations} ನಲ್ಲಿ ದೋಷ ಕಂಡುಬಂದಿದೆ. ಈ ಘಟಕಕ್ಕೆ ಕೈಯಿಂದ ತಪಾಸಣೆ ಅಗತ್ಯ.",
            "quality_fail": "🔄 ಚಿತ್ರ ಗುಣಮಟ್ಟ ಸಮಸ್ಯೆ: {reason}. ದಯವಿಟ್ಟು ಮತ್ತೆ ತೆಗೆಯಿರಿ.",
            "capture_guide": "ಕ್ಯಾಮೆರಾ ಸ್ಥಿರವಾಗಿ ಹಿಡಿದು, ಉತ್ತಮ ಬೆಳಕು ಖಚಿತಪಡಿಸಿ, ಮತ್ತು ಸಂಪೂರ್ಣ ಬಟ್ಟೆ ಮೇಲ್ಮೈ ಸೆರೆಹಿಡಿಯಿರಿ.",
        },
        "hi": {  # Hindi
            "PASS": "✅ कोई दोष नहीं मिला। यह इकाई अच्छी दिखती है।",
            "REVIEW": "⚠️ {locations} पर संदिग्ध क्षेत्र मिला। कृपया पर्यवेक्षक से जांच करवाएं।",
            "REJECT": "❌ {locations} पर दोष पाया गया। इस इकाई को मैनुअल निरीक्षण की जरूरत है।",
            "quality_fail": "🔄 छवि गुणवत्ता समस्या: {reason}। कृपया फोटो दोबारा लें।",
            "capture_guide": "कैमरा स्थिर रखें, अच्छी रोशनी सुनिश्चित करें, और पूरी कपड़े की सतह कैप्चर करें।",
        },
    }

    def guide_capture(self, language: str = "en") -> Dict[str, Any]:
        """Return capture guidance for the worker."""
        lang = self.LANGUAGE_TEMPLATES.get(language, self.LANGUAGE_TEMPLATES["en"])
        return {
            "agent": self.NAME,
            "action": "guide_capture",
            "message": lang["capture_guide"],
            "checklist": [
                "Camera distance: 30-50cm from surface",
                "Lighting: uniform, no shadows or glare",
                "Coverage: include full fabric width",
                "Stability: hold still for 1 second",
            ],
        }

    def explain_result(
        self,
        triage: str,
        defect_regions: List[Dict],
        language: str = "en",
        db: Optional[Session] = None,
        batch_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Explain AI result in plain language for the worker."""
        lang = self.LANGUAGE_TEMPLATES.get(language, self.LANGUAGE_TEMPLATES["en"])

        locations = ", ".join(
            [f"({r['x']},{r['y']})" for r in defect_regions[:3]]
        ) if defect_regions else "centre"

        message = lang.get(triage, lang["REVIEW"]).format(locations=locations)

        result = {
            "agent": self.NAME,
            "action": "explain_result",
            "triage": triage,
            "message": message,
            "defect_count": len(defect_regions),
            "supervisor_required": triage in ("REVIEW", "REJECT"),
            "disclaimer": "⚠️ AI assists — final decision always with supervisor",
        }

        if db:
            _log_agent_action(db, self.NAME, "explain_result", batch_id,
                              {"triage": triage, "language": language}, result)

        return result

    def get_product_spec(self, product_id: str, db: Session) -> Dict[str, Any]:
        """Retrieve approved product specification for the worker."""
        from core.models import Product
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return {"error": "Product not found"}

        result = {
            "agent": self.NAME,
            "action": "get_spec",
            "product_name": product.name,
            "spec_version": product.spec_version,
            "defect_categories": product.defect_categories,
            "category": product.category,
        }
        _log_agent_action(db, self.NAME, "get_spec", None,
                          {"product_id": product_id}, result)
        return result


# ─────────────────────────────────────────────────────────────────
# AGENT 2: QUALITY ANALYSIS AGENT
# ─────────────────────────────────────────────────────────────────

class QualityAnalysisAgent:
    """
    Mines stored inspection records for recurring defect patterns.
    Surfaces batch drift and quality trends.
    Works exclusively from stored data — no inference beyond the data.
    """

    NAME = "quality_analysis"

    def analyse_batch_trends(self, db: Session, product_id: Optional[str] = None) -> Dict[str, Any]:
        """Find defect patterns across recent batches."""
        query = db.query(Batch)
        if product_id:
            query = query.filter(Batch.product_id == product_id)

        batches = query.order_by(Batch.created_at.desc()).limit(20).all()

        if not batches:
            return {"agent": self.NAME, "action": "batch_trends", "insight": "No batches found yet."}

        # Aggregate stats
        total_batches = len(batches)
        avg_defect_rate = sum(b.defect_units / max(b.inspected_units, 1) for b in batches) / total_batches
        avg_coverage = sum(b.coverage_pct for b in batches) / total_batches
        reject_batches = sum(1 for b in batches if b.status == StatusEnum.REJECT)

        # Defect type frequency
        all_defects = db.query(Defect).filter(
            Defect.batch_id.in_([b.id for b in batches]),
            Defect.is_confirmed == True
        ).all()

        defect_counts: Dict[str, int] = {}
        for d in all_defects:
            defect_counts[d.defect_type] = defect_counts.get(d.defect_type, 0) + 1

        top_defects = sorted(defect_counts.items(), key=lambda x: x[1], reverse=True)[:5]

        # Trend: is defect rate improving or worsening?
        if len(batches) >= 4:
            recent_rate = sum(b.defect_units / max(b.inspected_units, 1) for b in batches[:5]) / 5
            older_rate = sum(b.defect_units / max(b.inspected_units, 1) for b in batches[-5:]) / 5
            trend = "improving" if recent_rate < older_rate else "worsening" if recent_rate > older_rate else "stable"
        else:
            trend = "insufficient_data"

        insights = []
        if avg_defect_rate > 0.1:
            insights.append(f"⚠️ High defect rate: {avg_defect_rate:.1%} average across {total_batches} batches")
        if avg_coverage < 0.75:
            insights.append(f"📊 Low inspection coverage: {avg_coverage:.1%} average — recommend increasing to 90%+")
        if reject_batches > total_batches * 0.3:
            insights.append(f"🔴 {reject_batches}/{total_batches} batches rejected — investigate root cause")
        if top_defects:
            insights.append(f"🔍 Most common defect: {top_defects[0][0]} ({top_defects[0][1]} occurrences)")

        result = {
            "agent": self.NAME,
            "action": "batch_trends",
            "batches_analysed": total_batches,
            "avg_defect_rate_pct": round(avg_defect_rate * 100, 2),
            "avg_coverage_pct": round(avg_coverage, 2),
            "defect_trend": trend,
            "top_defects": [{"type": t, "count": c} for t, c in top_defects],
            "reject_count": reject_batches,
            "insights": insights,
            "disclaimer": "Analysis based on stored inspection records only.",
            "generated_at": datetime.utcnow().isoformat(),
        }

        _log_agent_action(db, self.NAME, "batch_trends",
                          None, {"product_id": product_id}, result)
        return result

    def surface_recurring_defects(self, batch_id: str, db: Session) -> Dict[str, Any]:
        """Find if defects in this batch recur from previous batches."""
        batch = db.query(Batch).filter(Batch.id == batch_id).first()
        if not batch:
            return {"error": "Batch not found"}

        current_defects = db.query(Defect).filter(
            Defect.batch_id == batch_id, Defect.is_confirmed == True
        ).all()

        current_types = set(d.defect_type for d in current_defects)

        # Check last 10 batches for same product
        past_batches = db.query(Batch).filter(
            Batch.product_id == batch.product_id,
            Batch.id != batch_id
        ).order_by(Batch.created_at.desc()).limit(10).all()

        recurring = []
        for defect_type in current_types:
            past_count = db.query(Defect).filter(
                Defect.batch_id.in_([b.id for b in past_batches]),
                Defect.defect_type == defect_type,
                Defect.is_confirmed == True
            ).count()
            if past_count > 0:
                recurring.append({
                    "type": defect_type,
                    "past_occurrences": past_count,
                    "alert": f"'{defect_type}' has appeared {past_count}x in recent batches — may indicate process issue"
                })

        result = {
            "agent": self.NAME,
            "action": "recurring_defects",
            "batch_id": batch_id,
            "recurring_defects": recurring,
            "recommendation": (
                "Investigate production line parameters" if recurring
                else "No recurring patterns detected."
            ),
            "disclaimer": "Pattern analysis from stored data only.",
        }

        _log_agent_action(db, self.NAME, "recurring_defects", batch_id,
                          {"batch_id": batch_id}, result)
        return result


# ─────────────────────────────────────────────────────────────────
# AGENT 3: DOCUMENTATION AGENT
# ─────────────────────────────────────────────────────────────────

class DocumentationAgent:
    """
    Assembles structured batch inspection reports.
    Flags missing or incomplete records.
    Requests owner approval gate.
    Never modifies inspection records — read-only on existing data.
    """

    NAME = "documentation"

    def assemble_batch_report(self, batch_id: str, db: Session) -> Dict[str, Any]:
        """Generate a structured batch report from inspection records."""
        batch = db.query(Batch).filter(Batch.id == batch_id).first()
        if not batch:
            return {"error": "Batch not found"}

        inspections = db.query(Inspection).filter(Inspection.batch_id == batch_id).all()
        defects = db.query(Defect).filter(
            Defect.batch_id == batch_id, Defect.is_confirmed == True
        ).all()

        # Completeness checks
        gaps = []
        if batch.inspected_units < batch.total_units * 0.8:
            gaps.append(f"⚠️ Coverage only {batch.coverage_pct:.1f}% — below 80% target (this is disclosed on the passport, not hidden)")
        if not batch.supervisor_name:
            gaps.append("⚠️ Supervisor name not recorded")
        unverified = [i for i in inspections if i.quality_gate_pass and i.triage_status in (StatusEnum.REVIEW, StatusEnum.REJECT) and not i.human_verified]
        if unverified:
            gaps.append(f"⚠️ {len(unverified)} REVIEW/REJECT cases await human verification")

        # Defect breakdown
        defect_summary: Dict[str, int] = {}
        for d in defects:
            defect_summary[d.defect_type] = defect_summary.get(d.defect_type, 0) + 1

        # Build report
        report = {
            "agent": self.NAME,
            "action": "assemble_report",
            "batch_code": batch.batch_code,
            "batch_id": batch_id,
            "report_generated_at": datetime.utcnow().isoformat(),
            "summary": {
                "total_units": batch.total_units,
                "inspected_units": batch.inspected_units,
                "passed_units": batch.passed_units,
                "defect_units": batch.defect_units,
                "coverage_pct": round(batch.coverage_pct, 1),
                "not_inspected": batch.total_units - batch.inspected_units,
            },
            "defect_breakdown": defect_summary,
            "total_confirmed_defects": len(defects),
            "supervisor": {
                "name": batch.supervisor_name or "Not recorded",
                "shift": batch.supervisor_shift or "Not recorded",
            },
            "owner_approved": batch.owner_approved,
            "owner_approved_at": batch.owner_approved_at.isoformat() if batch.owner_approved_at else None,
            "completeness_gaps": gaps,
            "ready_for_approval": len(gaps) == 0,
            "important_note": (
                "This report reflects what was actually inspected. "
                "Uninspected units are never marked as passed. "
                "This is inspection evidence, not statutory certification."
            ),
        }

        _log_agent_action(db, self.NAME, "assemble_report", batch_id,
                          {"batch_id": batch_id}, report)
        return report

    def check_missing_records(self, batch_id: str, db: Session) -> Dict[str, Any]:
        """Identify any missing or incomplete inspection records."""
        batch = db.query(Batch).filter(Batch.id == batch_id).first()
        if not batch:
            return {"error": "Batch not found"}

        inspections = db.query(Inspection).filter(Inspection.batch_id == batch_id).all()

        issues = []
        for insp in inspections:
            if not insp.quality_gate_pass:
                continue  # retake requests are not inspection evidence
            if not insp.human_verified and insp.triage_status in (StatusEnum.REVIEW, StatusEnum.REJECT):
                issues.append({
                    "inspection_id": insp.id,
                    "issue": f"{insp.triage_status.value} case pending human verification",
                    "triage": insp.triage_status,
                })
            if not insp.heatmap_url:
                issues.append({
                    "inspection_id": insp.id,
                    "issue": "Missing heatmap visualisation",
                })

        result = {
            "agent": self.NAME,
            "action": "check_missing",
            "batch_id": batch_id,
            "total_inspections": len(inspections),
            "issues_found": len(issues),
            "issues": issues[:20],  # cap output
            "recommendation": "Resolve all REVIEW cases before requesting owner approval."
            if issues else "All records complete — ready for owner approval.",
        }

        _log_agent_action(db, self.NAME, "check_missing", batch_id,
                          {"batch_id": batch_id}, result)
        return result

    def request_owner_approval(self, batch_id: str, owner_name: str, db: Session) -> Dict[str, Any]:
        """
        Prepare approval request for the owner.
        Does NOT approve automatically — just prepares and validates readiness.
        """
        batch = db.query(Batch).filter(Batch.id == batch_id).first()
        if not batch:
            return {"error": "Batch not found"}

        gaps_check = self.check_missing_records(batch_id, db)

        if gaps_check["issues_found"] > 0:
            return {
                "agent": self.NAME,
                "action": "approval_request",
                "status": "BLOCKED",
                "reason": f"{gaps_check['issues_found']} issues must be resolved before approval",
                "issues": gaps_check["issues"],
            }

        result = {
            "agent": self.NAME,
            "action": "approval_request",
            "status": "READY",
            "batch_code": batch.batch_code,
            "owner": owner_name,
            "message": (
                f"Batch {batch.batch_code} inspection is complete. "
                f"{batch.inspected_units}/{batch.total_units} units inspected "
                f"({batch.coverage_pct:.1f}% coverage). "
                f"{batch.defect_units} defects found and recorded. "
                "Review the report and sign off to generate the Quality Passport."
            ),
            "disclaimer": "Owner signature confirms the inspection record is accurate. "
                          "It does not constitute statutory quality certification.",
        }

        _log_agent_action(db, self.NAME, "approval_request", batch_id,
                          {"owner": owner_name}, result)
        return result


# ─────────────────────────────────────────────────────────────────
# Agent Registry
# ─────────────────────────────────────────────────────────────────

inspection_assistant = InspectionAssistant()
quality_analysis_agent = QualityAnalysisAgent()
documentation_agent = DocumentationAgent()
