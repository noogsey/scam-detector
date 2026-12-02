import json
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, engine, get_db
from app.detector import Detector, ModelNotTrained, get_detector
from app.models import Check
from app.schemas import CheckRequest, CheckResponse, CheckSummary, FeedbackRequest, Stats
from app.signals import find_red_flags


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Scam Detector API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB = Annotated[Session, Depends(get_db)]


def detector_dep() -> Detector:
    try:
        return get_detector()
    except ModelNotTrained as e:
        raise HTTPException(status_code=503, detail=str(e)) from e


DetectorDep = Annotated[Detector, Depends(detector_dep)]


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/check", response_model=CheckResponse)
def check_message(req: CheckRequest, db: DB, detector: DetectorDep) -> CheckResponse:
    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=422, detail="Message is empty")
    pred = detector.predict(text)
    row = Check(
        text=text,
        probability=pred.probability,
        verdict=pred.verdict,
        model_version=detector.version,
    )
    db.add(row)
    db.commit()
    return CheckResponse(
        id=row.id,
        probability=pred.probability,
        verdict=pred.verdict,
        suspicious_terms=pred.suspicious_terms,
        red_flags=find_red_flags(text),
        model_version=detector.version,
    )


@app.post("/api/checks/{check_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
def give_feedback(check_id: int, req: FeedbackRequest, db: DB) -> None:
    row = db.get(Check, check_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Check not found")
    row.user_label = int(req.is_scam)
    db.commit()


@app.get("/api/checks", response_model=list[CheckSummary])
def recent_checks(db: DB, limit: Annotated[int, Query(ge=1, le=100)] = 20) -> list[Check]:
    return list(db.scalars(select(Check).order_by(Check.id.desc()).limit(limit)))


@app.get("/api/stats", response_model=Stats)
def stats(db: DB) -> Stats:
    total = db.scalar(select(func.count(Check.id))) or 0
    flagged = db.scalar(select(func.count(Check.id)).where(Check.verdict == "likely_scam")) or 0
    labeled = db.execute(
        select(Check.verdict, Check.user_label).where(Check.user_label.is_not(None))
    ).all()
    agree = sum(1 for v, y in labeled if (v == "likely_scam") == bool(y))
    try:
        metrics = json.loads(settings.metrics_path.read_text())
    except (OSError, ValueError):
        metrics = None
    return Stats(
        total_checks=total,
        flagged_as_scam=flagged,
        feedback_count=len(labeled),
        feedback_agreement=round(agree / len(labeled), 3) if labeled else None,
        model_metrics=metrics,
    )
