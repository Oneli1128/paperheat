import os

os.environ["PAPERHEAT_EMBEDDINGS"] = "off"

from app.ingestion import segment
from app.topics import Topic, classify, heatmap

TOPICS = [Topic(name="Graphs", keywords=["dijkstra", "shortest path"]),
          Topic(name="Hashing", keywords=["hash table", "collision"])]


def test_segment_keeps_subparts_and_pages():
    qs = segment(["Question 1\n(a) Define a heap.\n", "Question 2\nExplain hashing."])
    assert [(q.number, q.page) for q in qs] == [(1, 1), (2, 2)]
    assert "(a)" in qs[0].text


def test_bare_numbering_must_be_sequential():
    assert [q.number for q in segment(["1. First\n7. a list item\n2. Second"])] == [1, 2]


def test_classify():
    labels, method = classify(["Run Dijkstra for the shortest path.", "Describe photosynthesis."], TOPICS)
    assert method == "tfidf"
    assert [n for n, _ in labels] == ["Graphs", "Unclassified"]


def test_recent_years_weigh_more():
    rows = heatmap([("Graphs", 2023), ("Hashing", 2025)], TOPICS)["rows"]
    assert rows[1]["trend_weight"] > rows[0]["trend_weight"]
