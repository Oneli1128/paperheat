"""FastAPI routes: upload papers, list questions, build a heatmap."""
import hashlib

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select

from .db import Base, Paper, QuestionRow, SessionLocal, engine
from .ingestion import IngestionError, extract_pages, segment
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
