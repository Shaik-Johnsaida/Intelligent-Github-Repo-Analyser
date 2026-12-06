from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AnalysisSnapshot(Base):
    __tablename__ = "analysis_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(
        Integer,
        ForeignKey("repositories.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    commit_sha = Column(String(64), index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True, nullable=False)
    overall_score = Column(Float, nullable=False)
    overall_level = Column(String(50), nullable=False)
    dimension_scores = Column(JSON, nullable=False)
    file_signals = Column(JSON, nullable=False)
    fix_priorities = Column(JSON, nullable=False)
    contract_findings = Column(JSON, nullable=False)
    ownership_concentration = Column(Float, nullable=False, default=0.0)
    totals = Column(JSON, nullable=False)

    repository = relationship("Repository", back_populates="snapshots")
