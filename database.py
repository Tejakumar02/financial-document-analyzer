"""
database.py — Bonus Feature: Database Integration
Stores analysis results and user data using SQLAlchemy ORM.
Supports SQLite for local development and PostgreSQL for production.
"""

import os
from datetime import datetime
from sqlalchemy import create_engine, Column, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

# Use SQLite for local dev; switch to PostgreSQL in production via env var
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./financial_analyzer.db")

engine = create_engine(
    DATABASE_URL,
    # SQLite specific: disable same-thread check for FastAPI async compatibility
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class AnalysisResult(Base):
    """Stores each financial document analysis request and its result."""
    __tablename__ = "analysis_results"

    id = Column(String, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    query = Column(Text, nullable=False)
    analysis = Column(Text, nullable=True)          # NULL until completed
    status = Column(String, default="queued")       # queued | processing | completed | failed
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)
