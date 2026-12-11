"""
Offline Sync API — Slide 9: Offline-First Technical Architecture
Industrial AI that does not depend on continuous internet connectivity.
Captures, local AI inspection, storage, reports, and owner approvals run 100% locally.
When connection is restored, approved batch records and tamper signatures queue and sync to cloud.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Dict, Any, List
from core.database import get_db
from core.models import Batch, SyncQueue, Passport

router = APIRouter(prefix="/sync", tags=["Offline-First Sync Layer"])


class NetworkToggleRequest(BaseModel):
    is_online: bool = Field(..., example=True)


# In-memory simulated network status
NETWORK_STATE = {
    "is_online": True,
    "last_connection_detected": datetime.utcnow().isoformat(),
    "edge_node_id": "EDGE-STATION-BLR-04",
    "cloud_sync_endpoint": "https://cloud.qualitysaathi.in/api/v1/sync"
}


@router.get("/status")
def get_sync_status(db: Session = Depends(get_db)):
    """Slide 9: Check local offline edge status & pending cloud sync queue."""
    pending_count = db.query(SyncQueue).filter(SyncQueue.synced == False).count()
    unsynced_batches = db.query(Batch).filter(
        Batch.owner_approved == True, Batch.synced_to_cloud == False
    ).count()

    return {
        "network": NETWORK_STATE,
        "offline_first_guarantee": "All inspection, triage, and owner sign-offs run 100% offline on local edge station.",
        "pending_sync_queue": pending_count + unsynced_batches,
        "synced_batches_count": db.query(Batch).filter(Batch.synced_to_cloud == True).count(),
        "total_approved_batches": db.query(Batch).filter(Batch.owner_approved == True).count()
    }


@router.post("/toggle-network")
def toggle_network_state(payload: NetworkToggleRequest):
    """Simulate switching between Factory Floor Offline Mode and Online Sync Mode."""
    NETWORK_STATE["is_online"] = payload.is_online
    if payload.is_online:
        NETWORK_STATE["last_connection_detected"] = datetime.utcnow().isoformat()
    return {
        "status": "UPDATED",
        "is_online": NETWORK_STATE["is_online"],
        "message": "Connected to cloud relay" if payload.is_online else "Operating in zero-internet offline mode"
    }


@router.post("/trigger")
def trigger_cloud_sync(db: Session = Depends(get_db)):
    """Simulate cloud sync run: upload approved batch records & cryptographic hashes to cloud."""
    if not NETWORK_STATE["is_online"]:
        return {
            "status": "QUEUED",
            "message": "Edge station is currently offline. Records safely stored locally in SQLite.",
            "synced_count": 0
        }

    # Find unsynced approved batches
    batches_to_sync = db.query(Batch).filter(
        Batch.owner_approved == True, Batch.synced_to_cloud == False
    ).all()

    synced_items = []
    for b in batches_to_sync:
        b.synced_to_cloud = True
        synced_items.append({
            "batch_code": b.batch_code,
            "passport_code": b.passport.passport_code if b.passport else None,
            "units_inspected": b.inspected_units,
            "tamper_hash": b.passport.digital_signature if b.passport else "SIG-LOCAL"
        })

    # Mark queue items
    queue_items = db.query(SyncQueue).filter(SyncQueue.synced == False).all()
    for q in queue_items:
        q.synced = True
        q.synced_at = datetime.utcnow()

    db.commit()

    return {
        "status": "SUCCESS",
        "message": f"Successfully synchronized {len(batches_to_sync)} approved batch passports to central cloud registry.",
        "synced_batches": synced_items,
        "synced_at": datetime.utcnow().isoformat()
    }
