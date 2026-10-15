from sqlalchemy import Column, Integer, String, Float, JSON, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class ContributorRecord(Base):
    __tablename__ = "contributors"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), index=True, nullable=False)
    name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=True)
    commit_count = Column(Integer, default=0)
    lines_added = Column(Integer, default=0)
    lines_deleted = Column(Integer, default=0)
    ownership_percentage = Column(Float, default=0.0)
    modules_owned = Column(JSON, nullable=True) # {"module/path": ownership_ratio}
    evidence = Column(JSON, nullable=True) # concrete commits, files, churn stats

    repository = relationship("Repository", back_populates="contributors")
