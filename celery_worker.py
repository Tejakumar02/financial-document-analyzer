"""
celery_worker.py — Bonus Feature: Queue Worker Model
Handles concurrent analysis requests using Celery + Redis.

Start the worker with:
    celery -A celery_worker worker --loglevel=info --concurrency=4

Requirements:
    pip install celery redis
    Redis must be running: docker run -d -p 6379:6379 redis:alpine
"""

import os
from celery import Celery
from sqlalchemy.orm import Session

from database import SessionLocal, AnalysisResult

# ─── Celery App Configuration ─────────────────────────────────────────────────
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Retry failed tasks up to 3 times with exponential backoff
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_max_retries=3,
)


def _update_db_status(task_id: str, status: str, analysis: str = None):
    """Helper to update the database record for a given task."""
    db: Session = SessionLocal()
    try:
        record = db.query(AnalysisResult).filter(AnalysisResult.id == task_id).first()
        if record:
            record.status = status
            if analysis is not None:
                record.analysis = analysis
            db.commit()
    finally:
        db.close()


@celery_app.task(bind=True, name="run_crew_async")
def run_crew_async(self, task_id: str, query: str, file_path: str):
    """
    Celery task: Run the CrewAI financial analysis pipeline asynchronously.

    This allows multiple documents to be analyzed concurrently without blocking
    the FastAPI HTTP server. Each task runs in its own worker process.

    Args:
        task_id: UUID for this analysis job (matches DB record)
        query: User's question about the document
        file_path: Path to the uploaded PDF file
    """
    _update_db_status(task_id, "processing")

    try:
        # Import here to avoid circular imports and keep workers lightweight
        from crewai import Crew, Process
        from agents import financial_analyst, verifier
        from task import analyze_financial_document as analyze_task, verification as verification_task

        crew = Crew(
            agents=[verifier, financial_analyst],
            tasks=[verification_task, analyze_task],
            process=Process.sequential,
            verbose=True,
        )

        result = crew.kickoff(inputs={
            "query": query,
            "file_path": file_path,
        })

        _update_db_status(task_id, "completed", str(result))
        return {"status": "completed", "task_id": task_id}

    except Exception as exc:
        _update_db_status(task_id, "failed", str(exc))

        # Retry with exponential backoff on transient failures
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)

    finally:
        # Clean up uploaded file after processing
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
