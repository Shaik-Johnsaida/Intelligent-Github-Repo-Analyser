from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Float
from sqlalchemy.orm import relationship
from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Repository(Base):
    __tablename__ = "repositories"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(500), unique=True, index=True, nullable=False)
    name = Column(String(200), nullable=False)
    owner = Column(String(200), nullable=False)
    default_branch = Column(String(100), default="main")
    local_path = Column(String(500), nullable=True)
    status = Column(String(50), default="pending", index=True) # pending, analyzing, completed, failed
    progress_stage = Column(String(100), default="Queued")
    progress_percent = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    analyzed_at = Column(DateTime(timezone=True), nullable=True)
    stats = Column(JSON, nullable=True) # file_count, commit_count, language_distribution, loc, etc.

    commits = relationship("CommitRecord", back_populates="repository", cascade="all, delete-orphan")
    contributors = relationship("ContributorRecord", back_populates="repository", cascade="all, delete-orphan")
    risk_fingerprint = relationship("RiskFingerprintRecord", back_populates="repository", uselist=False, cascade="all, delete-orphan")
    risk_timeline = relationship("RiskTimelineRecord", back_populates="repository", cascade="all, delete-orphan")
    change_impacts = relationship("ChangeImpactRecord", back_populates="repository", cascade="all, delete-orphan")
    propagation_graph = relationship("PropagationGraphRecord", back_populates="repository", uselist=False, cascade="all, delete-orphan")
    fix_priorities = relationship("FixPriorityRecord", back_populates="repository", cascade="all, delete-orphan")
    contract_findings = relationship("ContractFindingRecord", back_populates="repository", cascade="all, delete-orphan")
    snapshots = relationship(
        "AnalysisSnapshot",
        back_populates="repository",
        cascade="all, delete-orphan",
        order_by="AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc()",
    )
