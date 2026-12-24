"""Generate synthetic past papers (not real exam content)."""
from pathlib import Path

import fitz

PAPERS = {
    2023: ["Explain collision handling in a hash table.", "Apply Dijkstra to find the shortest path."],
    2024: ["Compare chaining and open addressing for a hash table collision.",
           "Trace AVL tree rotation after insertion."],
    2025: ["Run Dijkstra on the graph and state each shortest path.",
           "Show the AVL tree rotation needed to restore balance."],
}
for year, items in PAPERS.items():
    doc = fitz.open()
    body = "\n\n".join(f"Question {n}\n{q}" for n, q in enumerate(items, 1))
    doc.new_page().insert_text((50, 60), f"DEMO101 Final {year}\n\n{body}")
    doc.save(Path(__file__).parent / f"demo101_{year}.pdf")
