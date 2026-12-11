"""
QualitySaathi AI — Database Models
All core entities matching Tech4Bharat Problem 4.2 specs:
Product, Batch, Inspection, Defect, Passport, AgentLog, SyncQueue
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text,
    ForeignKey, Enum as SAEnum, JSON
)
from sqlalchemy.orm import relationship
from .database import Base
import enum


def gen_id():
    return str(uuid.uuid4())


class StatusEnum(str, enum.Enum):
    PASS = "PASS"
    REVIEW = "REVIEW"
    REJECT = "REJECT"
    PENDING = "PENDING"


class Product(Base):
    __tablename__ = "products"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String(200), nullable=False)
    category = Column(String(100), default="textile")  # textile, packaging, components
    spec_version = Column(String(20), default="v1.0")
    gsm = Column(Integer, default=220)
    defect_categories = Column(JSON, default=lambda: ["holes", "stains", "broken_threads", "weave_anomaly"])
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    batches = relationship("Batch", back_populates="product")


class Batch(Base):
    __tablename__ = "batches"

    id = Column(String, primary_key=True, default=gen_id)
    batch_code = Column(String(50), unique=True, nullable=False)  # e.g. QSA-1142
    manufacturer_name = Column(String(200), default="Sri Lakshmi Textiles")
    product_id = Column(String, ForeignKey("products.id"))
    total_units = Column(Integer, default=500)
    inspected_units = Column(Integer, default=0)
    passed_units = Column(Integer, default=0)
    defect_units = Column(Integer, default=0)
    coverage_pct = Column(Float, default=0.0)
    status = Column(SAEnum(StatusEnum), default=StatusEnum.PENDING)
    supervisor_name = Column(String(100), default="R. Kumar")
    supervisor_shift = Column(String(50), default="Shift B")
    owner_name = Column(String(100), default="S. Murthy")
    owner_approved = Column(Boolean, default=False)
    owner_approved_at = Column(DateTime, nullable=True)
    synced_to_cloud = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    product = relationship("Product", back_populates="batches")
    inspections = relationship("Inspection", back_populates="batch", cascade="all, delete-orphan")
    passport = relationship("Passport", back_populates="batch", uselist=False, cascade="all, delete-orphan")
    defects = relationship("Defect", back_populates="batch", cascade="all, delete-orphan")


class Inspection(Base):
    __tablename__ = "inspections"

    id = Column(String, primary_key=True, default=gen_id)
    batch_id = Column(String, ForeignKey("batches.id"))
    unit_sequence = Column(Integer, default=1)
    image_url = Column(String(500))
    heatmap_url = Column(String(500), nullable=True)
    bbox_url = Column(String(500), nullable=True)

    # AI Results
    quality_gate_pass = Column(Boolean, default=True)   # blur/lighting check
    blur_score = Column(Float, nullable=True)
    brightness_score = Column(Float, nullable=True)
    anomaly_score = Column(Float, nullable=True)
    triage_status = Column(SAEnum(StatusEnum), default=StatusEnum.PASS)

    # Defect regions: [{"x": 120, "y": 80, "w": 45, "h": 50, "label": "hole", "confidence": 0.88}]
    defect_regions = Column(JSON, default=list)
    model_used = Column(String(50), default="patchcore")

    # Human Verification Gate (Slide 6 & 8)
    human_verified = Column(Boolean, default=False)
    human_verdict = Column(SAEnum(StatusEnum), nullable=True)
    verified_by = Column(String(100), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    verification_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    batch = relationship("Batch", back_populates="inspections")


class Defect(Base):
    __tablename__ = "defects"

    id = Column(String, primary_key=True, default=gen_id)
    batch_id = Column(String, ForeignKey("batches.id"))
    inspection_id = Column(String, ForeignKey("inspections.id"), nullable=True)
    defect_type = Column(String(100))  # holes, stains, broken_threads
    confidence = Column(Float, default=0.85)
    bbox = Column(JSON, nullable=True)  # {"x": 100, "y": 100, "w": 50, "h": 50}
    is_confirmed = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    batch = relationship("Batch", back_populates="defects")


class Passport(Base):
    __tablename__ = "passports"

    id = Column(String, primary_key=True, default=gen_id)
    batch_id = Column(String, ForeignKey("batches.id"), unique=True)
    passport_code = Column(String(100), unique=True)  # QSA-PASS-1142
    qr_code_url = Column(String(500))
    digital_signature = Column(String(256))  # SHA-256 tamper-proof record hash
    summary = Column(JSON)  # Complete snapshot
    issued_at = Column(DateTime, default=datetime.utcnow)
    is_valid = Column(Boolean, default=True)

    batch = relationship("Batch", back_populates="passport")


class AgentLog(Base):
    __tablename__ = "agent_logs"

    id = Column(String, primary_key=True, default=gen_id)
    agent_name = Column(String(100))  # inspection_assistant / quality_analysis / documentation
    action = Column(String(200))
    batch_id = Column(String, nullable=True)
    input_data = Column(JSON, nullable=True)
    output_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SyncQueue(Base):
    __tablename__ = "sync_queue"

    id = Column(String, primary_key=True, default=gen_id)
    entity_type = Column(String(50))  # batch, inspection, passport
    entity_id = Column(String(100))
    action = Column(String(50))  # create, update
    payload = Column(JSON)
    synced = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    synced_at = Column(DateTime, nullable=True)
