"""Hybrid question-to-topic mapping and heatmap statistics."""
import os
from functools import lru_cache

from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

UNCLASSIFIED = "Unclassified"
# Why different: embedding cosines run much higher than sparse TF-IDF cosines.
# These are starting values; tune them on hand-labelled questions.
THRESHOLDS = {"embedding": 0.25, "tfidf": 0.12}
DECAY = 0.8  # each year older counts 20% less, as syllabi and examiners drift


class Topic(BaseModel):
    name: str = Field(min_length=1)
    keywords: list[str] = []


@lru_cache(maxsize=1)
def _model():
    """Load the embedding model, or None so callers fall back to TF-IDF."""
    if os.getenv("PAPERHEAT_EMBEDDINGS") == "off":
        return None
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer("all-MiniLM-L6-v2")
    except Exception:  # not installed, or offline with no cached weights
        return None


def classify(texts: list[str], topics: list[Topic]) -> tuple[list[tuple[str, float]], str]:
    """Return (topic, confidence) per question and the method used."""
    docs = [" ".join([t.name, *t.keywords]) for t in topics]
    model = _model()
    method = "embedding" if model else "tfidf"
    if not texts:
        return [], method
    if model:
        sims = cosine_similarity(model.encode(texts), model.encode(docs))
    else:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit(texts + docs)
        sims = cosine_similarity(vec.transform(texts), vec.transform(docs))
    results = []
    for text, row in zip(texts, sims):
        padded = f" {' '.join(''.join(c if c.isalnum() else ' ' for c in text.lower()).split())} "
        scores = []
        for topic, sim in zip(topics, row):
            hits = sum(f" {k.lower()} " in padded for k in topic.keywords)
            # Why 60/40: similarity generalises, while the user's tags are precise.
            # Two tag hits give the full keyword score.
            scores.append(0.6 * float(sim) + 0.4 * min(hits / 2, 1.0))
        best = max(range(len(topics)), key=scores.__getitem__)
        name = topics[best].name if scores[best] >= THRESHOLDS[method] else UNCLASSIFIED
        results.append((name, round(scores[best], 3)))
    return results, method


def heatmap(labels: list[tuple[str, int]], topics: list[Topic]) -> dict:
    """Build a topics x years matrix from (topic, year) pairs."""
    years = sorted({y for _, y in labels})
    names = [t.name for t in topics] + [UNCLASSIFIED]
    matrix = [[sum(1 for n, y in labels if n == name and y == year) for year in years]
              for name in names]
    totals = [sum(col) for col in zip(*matrix)] if years else []
    decay = [DECAY ** (years[-1] - y) for y in years]
    rows = []
    for name, counts in zip(names, matrix):
        # Why shares: a year with more questions or papers must not dominate.
        weight = (sum(d * c / n for d, c, n in zip(decay, counts, totals)) / sum(decay)
                  if years else 0.0)
        rows.append({"topic": name, "counts": counts, "frequency": sum(counts),
                     "trend_weight": round(weight, 4)})
    return {"years": years, "rows": rows}
