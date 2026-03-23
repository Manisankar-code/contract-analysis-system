"""
FastAPI REST API for Contract Analysis System
Provides endpoints for uploading and analyzing contracts.
"""

import sys
import logging
import uuid
import tempfile
from typing import Optional, List
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

# ── path fix ──────────────────────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.config import APIConfig, PipelineConfig, create_required_dirs, DATA_DIR
from src.pipeline.contract_pipeline import create_pipeline
from src.utils.data_structures import EntityType, ClauseType
from src.utils.file_loader import ContractFileManager

logger = logging.getLogger(__name__)

# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="Contract Analysis System API",
    description="AI-powered legal contract analysis using NLP and OCR",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Global singletons
pipeline = None
file_manager = None


# ── Pydantic schemas ──────────────────────────────────────────────────────────

class AnalysisResponse(BaseModel):
    """Complete analysis response model."""
    document_id: str
    timestamp: str
    text_length: int
    entities: dict = Field(default_factory=dict)
    clauses: dict = Field(default_factory=dict)
    summary: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    models_loaded: bool


class TextAnalysisRequest(BaseModel):
    """Request body for /analyze-text endpoint."""
    text: str = Field(..., description="Contract text to analyse", min_length=10)
    document_id: Optional[str] = Field(None, description="Optional custom document ID")


# ── Lifecycle ─────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup_event():
    global pipeline, file_manager
    logger.info("Starting Contract Analysis API…")
    try:
        create_required_dirs()
        pipeline = create_pipeline(PipelineConfig())
        file_manager = ContractFileManager(DATA_DIR)
        logger.info("Startup complete.")
    except Exception as exc:
        logger.error(f"Startup error: {exc}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down Contract Analysis API.")


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check API health status."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        models_loaded=pipeline is not None,
    )


@app.get("/entity-types", tags=["Info"])
async def list_entity_types():
    """List all supported entity types."""
    return {"entity_types": [e.value for e in EntityType]}


@app.get("/clause-types", tags=["Info"])
async def list_clause_types():
    """List all supported clause types."""
    return {"clause_types": [c.value for c in ClauseType]}


@app.post("/analyze", response_model=AnalysisResponse, tags=["Analysis"])
async def analyze_contract(
    file: UploadFile = File(..., description="Contract file (PDF, image, or text)"),
    enhance_ocr: bool = Query(False, description="Use OCR enhancement for digital PDFs"),
    entity_threshold: float = Query(0.5, ge=0.0, le=1.0, description="Entity confidence threshold"),
    clause_threshold: float = Query(0.3, ge=0.0, le=1.0, description="Clause confidence threshold"),
):
    """
    Upload and analyse a contract document.

    Accepts PDF, images (PNG, JPEG, TIFF), or text files.
    Returns extracted entities and classified clauses.
    """
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialised")

    try:
        # Write upload to temp file
        suffix = Path(file.filename or "contract.txt").suffix or ".txt"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(await file.read())
            tmp_path = Path(tmp.name)

        logger.info(f"Processing uploaded file: {file.filename}")

        result = pipeline.analyze_document(tmp_path, enhance_with_ocr=enhance_ocr)

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error analysing contract: {exc}")
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(exc)}")
    finally:
        tmp_path.unlink(missing_ok=True)

    return _build_response(result)


@app.post("/analyze-text", response_model=AnalysisResponse, tags=["Analysis"])
async def analyze_text(body: TextAnalysisRequest):
    """
    Analyse raw contract text (no file upload needed).

    Send JSON body with `text` field and optional `document_id`.
    """
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialised")

    try:
        result = pipeline.analyze_text(body.text, body.document_id)
    except Exception as exc:
        logger.error(f"Error analysing text: {exc}")
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(exc)}")

    return _build_response(result)


# ── Response builder ──────────────────────────────────────────────────────────

def _build_response(result) -> AnalysisResponse:
    response = AnalysisResponse(
        document_id=result.document_id,
        timestamp=result.timestamp.isoformat(),
        text_length=len(result.text),
        summary={
            "total_entities": len(result.entities),
            "total_clauses": len(result.clauses),
            "entity_types": list({e.entity_type.value for e in result.entities}),
            "clause_types": list({c.clause_type.value for c in result.clauses}),
        },
        metadata=result.metadata,
    )

    for entity_type in {e.entity_type for e in result.entities}:
        ents = [e for e in result.entities if e.entity_type == entity_type]
        response.entities[entity_type.value] = [
            {
                "text": e.text,
                "confidence": round(e.confidence, 4),
                "position": {"start": e.start, "end": e.end},
            }
            for e in ents
        ]

    for clause_type in {c.clause_type for c in result.clauses}:
        cls = [c for c in result.clauses if c.clause_type == clause_type]
        response.clauses[clause_type.value] = [
            {
                "text": c.text[:300] + "…" if len(c.text) > 300 else c.text,
                "confidence": round(c.confidence, 4),
                "position": {"start": c.start, "end": c.end},
            }
            for c in cls
        ]

    return response


# ── Entry point ───────────────────────────────────────────────────────────────

def run_api(config: Optional[APIConfig] = None):
    """Run the FastAPI server."""
    config = config or APIConfig()
    logger.info(f"Starting API server on {config.host}:{config.port}")
    uvicorn.run(
        "src.api.main:app",
        host=config.host,
        port=config.port,
        reload=config.reload,
        log_level="info",
    )


if __name__ == "__main__":
    run_api()