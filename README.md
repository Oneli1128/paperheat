# PaperHeat
Past-paper topic heatmaps for engineering students. **Status: phase 3 of 3.**

```mermaid
flowchart LR
  PDF --> I[ingestion] --> DB[(SQLite)] --> T[topics: embeddings or TF-IDF] --> H[heatmap API]
  H --> S[scoring + scheduler] --> UI[React UI]
```

## Run (Python 3.11+)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt     # or requirements-ml.txt for embeddings
python ../samples/make_samples.py
pytest
uvicorn app.main:app --reload       # API docs at http://localhost:8000/docs
```

## Sample requests (from `backend/`)
```bash
curl -F course_code=DEMO101 -F year=2025 -F exam_type=final \
     -F files=@../samples/demo101_2025.pdf http://localhost:8000/api/papers
curl -H "Content-Type: application/json" -d @../samples/syllabus.json \
     http://localhost:8000/api/heatmap
```

## Study plans (from `backend/`)
```bash
curl -H "Content-Type: application/json" -d @../samples/plan.json http://localhost:8000/api/plans
curl -X PATCH http://localhost:8000/api/plans/1/blocks/1
curl "http://localhost:8000/api/plans/1/export?format=md"
```
Priority = frequency weight x (0.2 + 0.8 x weakness gap).

## Web UI
With the API running, in a second terminal (Node 22.12+):
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. Or run both with `docker compose up`.

## Limitations
- No OCR. Scanned PDFs are rejected; a partly scanned PDF may lose pages silently.
- Segmentation expects `Question N`, `QN`, `N.` or `N)`. Cover-page instructions numbered this way can be mistaken for questions.
- One topic per question; thresholds are untuned.
- The first embedding run downloads the model.
- No authentication: run locally only.

## Suggested commits
1. `feat: ingest and segment past-paper PDFs`
2. `feat: hybrid topic mapping and heatmap API`
3. `test: segmentation, classification and trend weights`
4. `docs: README and synthetic samples`
