from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Float, JSON, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)

class RiskFingerprintRecord(Base):
    __tablename__ = "risk_fingerprints"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), unique=True, nullable=False)
    overall_score = Column(Float, nullable=False)
    overall_level = Column(String(50), nullable=False) # LOW, MEDIUM, HIGH, CRITICAL
    confidence = Column(String(50), default="HIGH") # HIGH, MEDIUM, LOW, INSUFFICIENT_EVIDENCE
    dimensions = Column(JSON, nullable=False) # dictionary containing the 7 dimensions with scores, evidence, files
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    repository = relationship("Repository", back_populates="risk_fingerprint")

class ChangeImpactRecord(Base):
    __tablename__ = "change_impact_predictions"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), index=True, nullable=False)
    target_file = Column(String(500), index=True, nullable=False)
    risk_score = Column(Float, nullable=False)
    risk_level = Column(String(50), nullable=False) # LOW, MEDIUM, HIGH, CRITICAL
    confidence = Column(String(50), default="HIGH")
    predicted_affected_files = Column(JSON, nullable=False) # list of file paths
    predicted_affected_modules = Column(JSON, nullable=False)
    estimated_change_scope = Column(String(50), nullable=False) # ISOLATED, LOCAL, MODERATE, EXTENSIVE
    historical_evidence = Column(JSON, nullable=False) # churn, defect frequency, couplings
    contributing_factors = Column(JSON, nullable=False) # list of human-readable factors
    explanation = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    repository = relationship("Repository", back_populates="change_impacts")

class RiskTimelineRecord(Base):
    __tablename__ = "risk_timeline"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), index=True, nullable=False)
    period = Column(String(50), nullable=False) # YYYY-MM or commit interval
    commit_hash = Column(String(64), nullable=True)
    risk_score = Column(Float, nullable=False)
    risk_delta = Column(Float, default=0.0)
    contributing_events = Column(JSON, nullable=True) # list of correlated changes/events
    root_cause_analysis = Column(JSON, nullable=True) # evidence-backed correlation statements
    recorded_at = Column(DateTime, nullable=False)

    repository = relationship("Repository", back_populates="risk_timeline")

class PropagationGraphRecord(Base):
    __tablename__ = "propagation_graphs"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), unique=True, nullable=False)
    nodes = Column(JSON, nullable=False) # [{id, name, type, risk_score, risk_level, dependencies, dependents}]
    edges = Column(JSON, nullable=False) # [{source, target, relationship_type, weight, evidence}]
    blast_radius_summary = Column(JSON, nullable=True) # top risk propagation paths
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    repository = relationship("Repository", back_populates="propagation_graph")

class FixPriorityRecord(Base):
    __tablename__ = "fix_priorities"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), index=True, nullable=False)
    rank = Column(Integer, nullable=False)
    target_path = Column(String(500), nullable=False)
    priority = Column(String(50), nullable=False) # CRITICAL, HIGH, MEDIUM, LOW
    risk_score = Column(Float, nullable=False)
    evidence = Column(JSON, nullable=False) # concrete metrics (churn, complexity, tests, ownership)
    contributing_signals = Column(JSON, nullable=False) # detailed breakdown
    affected_components = Column(JSON, nullable=False)
    recommended_investigation = Column(Text, nullable=False)

    repository = relationship("Repository", back_populates="fix_priorities")

class ContractFindingRecord(Base):
    __tablename__ = "contract_findings"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), index=True, nullable=False)
    finding_type = Column(String(100), nullable=False) # API mismatch, missing doc, env var mismatch, etc.
    artifact_a = Column(String(200), nullable=False) # e.g., README.md
    artifact_b = Column(String(200), nullable=False) # e.g., app/api/users.py
    conflict = Column(Text, nullable=False)
    evidence = Column(JSON, nullable=False) # exact lines or extracted definitions
    severity = Column(String(50), default="MEDIUM") # HIGH, MEDIUM, LOW

    repository = relationship("Repository", back_populates="contract_findings")
