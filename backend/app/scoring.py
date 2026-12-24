"""Priority = how often a topic is examined x how weak the student is in it."""

# Why 0.2: a mastered but popular topic still deserves light revision.
MASTERY_FLOOR = 0.2
# Why 0.05: a topic never seen in past papers can still be examined.
UNSEEN_WEIGHT = 0.05
# Why 50: with no self-rating, assume neither strong nor weak.
DEFAULT_SCORE = 50.0


def priorities(rows: list[dict], scores: dict[str, float]) -> list[dict]:
    """Rank heatmap rows; scores are practice results from 0 to 100."""
    rows = [r for r in rows if r["topic"] != "Unclassified"]
    top = max((r["trend_weight"] for r in rows), default=0) or 1
    ranked = []
    for r in rows:
        score = scores.get(r["topic"], DEFAULT_SCORE)
        weight = max(r["trend_weight"] / top, UNSEEN_WEIGHT)
        gap = 1 - score / 100
        value = weight * (MASTERY_FLOOR + (1 - MASTERY_FLOOR) * gap)
        ranked.append({"topic": r["topic"], "score": score, "frequency_weight": round(weight, 3),
                       "priority": round(value, 4)})
    return sorted(ranked, key=lambda x: -x["priority"])
