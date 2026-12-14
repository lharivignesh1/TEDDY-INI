"""SQLAlchemy SQLite database setup and ORM models."""

from __future__ import annotations

import datetime as dt
import uuid
from typing import Generator

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

from backend.app.core.config import settings

DATABASE_URL = f"sqlite:///{settings.db_path.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=_uuid)
    name = Column(String(128), nullable=False)
    mode = Column(String(32), nullable=False, default="3d")
    style = Column(String(64), nullable=False, default="stylized")
    detail_level = Column(String(32), nullable=False, default="medium")
    prompt = Column(Text, nullable=False, default="")
    workspace_path = Column(String(512), nullable=False)
    blend_file = Column(String(512), nullable=True)
    preview_image = Column(String(512), nullable=True)
    status = Column(String(32), nullable=False, default="created")
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    jobs = relationship("GenerationJob", back_populates="project", cascade="all, delete-orphan")
    references = relationship("ReferenceImage", back_populates="project", cascade="all, delete-orphan")
    assets = relationship("ExportedAsset", back_populates="project", cascade="all, delete-orphan")


class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    status = Column(String(48), nullable=False, default="queued")
    current_operation = Column(String(256), nullable=False, default="Queued")
    prompt = Column(Text, nullable=False, default="")
    mode = Column(String(32), nullable=False, default="3d")
    plan_json = Column(Text, nullable=True)
    spec_json = Column(Text, nullable=True)
    error_json = Column(Text, nullable=True)
    log_path = Column(String(512), nullable=True)
    started_at = Column(DateTime, default=_utcnow)
    finished_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="jobs")


class ReferenceImage(Base):
    __tablename__ = "reference_images"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    filename = Column(String(256), nullable=False)
    file_path = Column(String(512), nullable=False)
    view_angle = Column(String(32), nullable=False, default="front")
    analysis_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    project = relationship("Project", back_populates="references")


class ExportedAsset(Base):
    __tablename__ = "exported_assets"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    asset_type = Column(String(32), nullable=False)  # blend, glb, svg, png, jpg
    file_path = Column(String(512), nullable=False)
    size_bytes = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=_utcnow)

    project = relationship("Project", back_populates="assets")


class AIModelRecord(Base):
    __tablename__ = "ai_models"

    name = Column(String(128), primary_key=True)
    size_bytes = Column(Integer, nullable=False, default=0)
    quantization = Column(String(32), nullable=True)
    vision_supported = Column(Boolean, default=False)
    is_active = Column(Boolean, default=False)
    is_vision_active = Column(Boolean, default=False)
    is_fallback = Column(Boolean, default=False)
    last_tested_at = Column(DateTime, nullable=True)


class UserSetting(Base):
    __tablename__ = "user_settings"

    key = Column(String(128), primary_key=True)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)


class TrainingDatasetRecord(Base):
    __tablename__ = "training_datasets"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), nullable=True)
    prompt = Column(Text, nullable=False)
    structured_output_json = Column(Text, nullable=False)
    approved_by_user = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)


class TrainingExperiment(Base):
    __tablename__ = "training_experiments"

    id = Column(String(36), primary_key=True, default=_uuid)
    base_model = Column(String(128), nullable=False)
    status = Column(String(32), nullable=False, default="planned")
    dataset_count = Column(Integer, default=0)
    loss = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
