from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class CommitRecord(Base):
    __tablename__ = "commits"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), index=True, nullable=False)
    commit_hash = Column(String(64), index=True, nullable=False)
    author_name = Column(String(200), nullable=True)
    author_email = Column(String(200), nullable=True)
    committed_datetime = Column(DateTime, nullable=False)
    message = Column(Text, nullable=True)
    insertions = Column(Integer, default=0)
    deletions = Column(Integer, default=0)
    files_changed = Column(JSON, nullable=True) # list of file paths modified in this commit

    repository = relationship("Repository", back_populates="commits")
