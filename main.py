from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import os
import uuid
import asyncio
from datetime import datetime

from crewai import Crew, Process

from agents import financial_analyst, verifier

# ─── FIX 15: 'from task import analyze_financial_document' caused a name collision
# because the FastAPI route function below was ALSO named 'analyze_financial_document'.
# Python silently overwrote the import with the function definition, so the task was
# never actually used in the crew. Fixed by aliasing the import.
from task import (
    analyze_financial_document as analyze_task,
    verification as verification_task,
    risk_assessment as risk_task,
)

from database import SessionLocal, AnalysisResult, init_db
from celery_worker import run_crew_async

app = FastAPI(
    title="Financial Document Analyzer API",
    description="AI-powered financial document analysis using CrewAI agents",
    version="2.0.0"
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()


# ─── Dependency: DB Session ───────────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─── Core crew runner ─────────────────────────────────────────────────────────
def run_crew(query: str, file_path: str = "data/sample.pdf") -> str:
    """Run the full CrewAI pipeline on the given file."""
    financial_crew = Crew(
        agents=[verifier, financial_analyst],
        tasks=[verification_task, analyze_task],
        process=Process.sequential,
        verbose=True,
    )

    # ─── FIX 16: file_path was accepted by run_crew() but NEVER passed into the crew.
    # Every analysis ran on the default 'data/sample.pdf' regardless of the upload.
    # Fixed by including file_path in the kickoff inputs dict.
    result = financial_crew.kickoff(inputs={
        "query": query,
        "file_path": file_path,
    })
    return str(result)


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "message": "Financial Document Analyzer API is running",
        "version": "2.0.0",
        "docs": "/docs"
    }


@app.get("/results", summary="List all past analyses")
async def list_results(db: Session = Depends(get_db)):
    """Return all stored analysis results from the database."""
    results = db.query(AnalysisResult).order_by(AnalysisResult.created_at.desc()).all()
    return {
        "count": len(results),
        "results": [
            {
                "id": r.id,
                "filename": r.filename,
                "query": r.query,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in results
        ]
    }


@app.get("/results/{result_id}", summary="Get a specific analysis result")
async def get_result(result_id: str, db: Session = Depends(get_db)):
    """Retrieve a specific analysis by ID."""
    result = db.query(AnalysisResult).filter(AnalysisResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail=f"Result '{result_id}' not found.")
    return {
        "id": result.id,
        "filename": result.filename,
        "query": result.query,
        "analysis": result.analysis,
        "status": result.status,
        "created_at": result.created_at.isoformat(),
    }


# ─── FIX 15 (continued): Route renamed from analyze_financial_document to
# analyze_document so it no longer collides with the imported task name.
@app.post("/analyze", summary="Analyze a financial document (synchronous)")
async def analyze_document(
    file: UploadFile = File(..., description="PDF financial document to analyze"),
    query: str = Form(
        default="Provide a comprehensive analysis of this financial document.",
        description="Specific question or analysis request"
    ),
    db: Session = Depends(get_db)
):
    """
    Upload a financial PDF and receive an AI-generated analysis.

    - **file**: PDF file (required)
    - **query**: Your specific question about the document (optional)

    Returns a structured analysis with financial insights, key metrics, and risk factors.
    """
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        os.makedirs("data", exist_ok=True)

        # Save uploaded file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Normalize empty query
        if not query or not query.strip():
            query = "Provide a comprehensive analysis of this financial document."

        # Save record to DB (status: processing)
        db_record = AnalysisResult(
            id=file_id,
            filename=file.filename,
            query=query.strip(),
            analysis=None,
            status="processing",
            created_at=datetime.utcnow(),
        )
        db.add(db_record)
        db.commit()

        # Run crew synchronously
        response = run_crew(query=query.strip(), file_path=file_path)

        # Update DB record with result
        db_record.analysis = response
        db_record.status = "completed"
        db.commit()

        return {
            "status": "success",
            "id": file_id,
            "query": query.strip(),
            "analysis": response,
            "file_processed": file.filename,
        }

    except Exception as e:
        # Update DB record with error
        try:
            record = db.query(AnalysisResult).filter(AnalysisResult.id == file_id).first()
            if record:
                record.status = "failed"
                record.analysis = str(e)
                db.commit()
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail=f"Error processing financial document: {str(e)}"
        )

    finally:
        # Clean up uploaded file after processing
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass


@app.post("/analyze/async", summary="Analyze a financial document (async via Celery queue)")
async def analyze_document_async(
    file: UploadFile = File(...),
    query: str = Form(default="Provide a comprehensive analysis of this financial document."),
    db: Session = Depends(get_db)
):
    """
    Queue a financial document analysis job. Returns immediately with a task ID.
    Poll GET /results/{id} to retrieve the result when complete.

    This endpoint uses Redis + Celery for concurrent request handling.
    """
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        os.makedirs("data", exist_ok=True)

        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        if not query or not query.strip():
            query = "Provide a comprehensive analysis of this financial document."

        # Save record to DB immediately
        db_record = AnalysisResult(
            id=file_id,
            filename=file.filename,
            query=query.strip(),
            analysis=None,
            status="queued",
            created_at=datetime.utcnow(),
        )
        db.add(db_record)
        db.commit()

        # Dispatch to Celery queue
        run_crew_async.delay(
            task_id=file_id,
            query=query.strip(),
            file_path=file_path
        )

        return {
            "status": "queued",
            "id": file_id,
            "message": f"Analysis queued. Poll GET /results/{file_id} for results.",
            "file_processed": file.filename,
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error queuing analysis: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
