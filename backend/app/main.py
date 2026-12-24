"""FastAPI routes: upload papers, list questions, build a heatmap."""
import hashlib

from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from .db import Base, Paper, Plan, QuestionRow, SessionLocal, engine
from .ingestion import IngestionError, extract_pages, segment
from .scheduler import Settings, schedule
from .scoring import priorities
from .topics import Topic, classify, heatmap

MAX_BYTES = 20 * 1024 * 1024
Base.metadata.create_all(engine)
app = FastAPI(title="PaperHeat")


class HeatmapRequest(BaseModel):
    course_code: str
    topics: list[Topic] = Field(min_length=1)


@app.post("/api/papers")
def upload(files: list[UploadFile] = File(...), course_code: str = Form(...),
           year: int = Form(..., ge=1990, le=2100), exam_type: str = Form(...)) -> list[dict]:
    """Ingest a batch; one bad file does not fail the others."""
    course, results = course_code.strip().upper(), []
    with SessionLocal() as db:
        for f in files:
            data = f.file.read(MAX_BYTES + 1)
            digest = hashlib.sha256(data).hexdigest()
            try:
                if len(data) > MAX_BYTES:
                    raise IngestionError("File exceeds 20 MB.")
                if db.scalar(select(Paper).filter_by(course_code=course, sha256=digest)):
                    raise IngestionError("Already uploaded.")
                questions = segment(extract_pages(data))
                if not questions:
                    raise IngestionError("No question numbering recognised.")
            except IngestionError as exc:
                results.append({"file": f.filename, "ok": False, "error": str(exc)})
                continue
            db.add(Paper(course_code=course, year=year, exam_type=exam_type,
                         filename=f.filename, sha256=digest,
                         questions=[QuestionRow(number=q.number, page=q.page, text=q.text)
                                    for q in questions]))
            db.commit()
            results.append({"file": f.filename, "ok": True, "questions": len(questions)})
    return results


def _load(course: str) -> list[dict]:
    with SessionLocal() as db:
        query = (select(QuestionRow).join(Paper)
                 .where(Paper.course_code == course.strip().upper())
                 .order_by(Paper.year, Paper.id, QuestionRow.number))
        return [{"text": q.text, "source": {"file": q.paper.filename, "year": q.paper.year,
                 "exam_type": q.paper.exam_type, "question": q.number, "page": q.page}}
                for q in db.scalars(query)]


@app.get("/api/papers/{course_code}/questions")
def questions(course_code: str) -> list[dict]:
    return _load(course_code)


@app.post("/api/heatmap")
def build_heatmap(req: HeatmapRequest) -> dict:
    """Classify on request, so syllabus edits need no re-upload."""
    items = _load(req.course_code)
    if not items:
        raise HTTPException(404, "No papers for this course.")
    labels, method = classify([i["text"] for i in items], req.topics)
    for item, (topic, confidence) in zip(items, labels):
        item.update(topic=topic, confidence=confidence)
    result = heatmap([(i["topic"], i["source"]["year"]) for i in items], req.topics)
    return {"method": method, **result, "questions": items}


class PlanRequest(HeatmapRequest):
    scores: dict[str, float] = {}
    settings: Settings


@app.post("/api/plans")
def create_plan(req: PlanRequest) -> dict:
    """Score topics, schedule them and save the plan."""
    if any(not 0 <= v <= 100 for v in req.scores.values()):
        raise HTTPException(422, "Scores must be between 0 and 100.")
    unknown = set(req.scores) - {t.name for t in req.topics}
    if unknown:
        raise HTTPException(422, f"Scores for unknown topics: {sorted(unknown)}")
    ranked = priorities(build_heatmap(req)["rows"], req.scores)
    data = {"priorities": ranked, "blocks": schedule(ranked, req.settings)}
    with SessionLocal() as db:
        plan = Plan(course_code=req.course_code.strip().upper(), data=data)
        db.add(plan)
        db.commit()
        return {"id": plan.id, "course_code": plan.course_code, **data}


def _plan(db, plan_id: int) -> Plan:
    plan = db.get(Plan, plan_id)
    if not plan:
        raise HTTPException(404, "Plan not found.")
    return plan


@app.patch("/api/plans/{plan_id}/blocks/{block_id}")
def toggle(plan_id: int, block_id: int) -> dict:
    """Flip a block between done and not done."""
    with SessionLocal() as db:
        plan = _plan(db, plan_id)
        blocks = [dict(b) for b in plan.data["blocks"]]
        block = next((b for b in blocks if b["id"] == block_id), None)
        if not block:
            raise HTTPException(404, "Block not found.")
        block["completed"] = not block["completed"]
        plan.data = {**plan.data, "blocks": blocks}  # reassign so the change is saved
        db.commit()
        return block


@app.get("/api/plans/{plan_id}/export")
def export(plan_id: int, format: Literal["md", "json"] = "md"):
    with SessionLocal() as db:
        plan = _plan(db, plan_id)
        if format == "json":
            return {"id": plan.id, "course_code": plan.course_code, **plan.data}
        lines = [f"# {plan.course_code} revision plan", "", "## Priorities"]
        lines += [f"- {p['topic']}: {p['priority']} (score {p['score']}%)"
                  for p in plan.data["priorities"]]
        lines += ["", "## Study blocks"]
        lines += [f"- [{'x' if b['completed'] else ' '}] {b['start'].replace('T', ' ')} "
                  f"to {b['end'][11:]}: {b['topic']}" for b in plan.data["blocks"]]
        return PlainTextResponse("\n".join(lines), media_type="text/markdown")
