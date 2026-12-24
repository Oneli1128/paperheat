"""PDF text extraction and question segmentation."""
import re
from dataclasses import dataclass

import fitz  # PyMuPDF

# Why 40: a typed exam page has hundreds of characters; image-only scans give ~0,
# sometimes a stray header. Better to reject than report an empty heatmap.
MIN_CHARS_PER_PAGE = 40

HEADED = re.compile(r"^\s*(?:Question|Q\.?)\s*(\d{1,2})\b[.):]?", re.I | re.M)
BARE = re.compile(r"^\s*(\d{1,2})[.)]\s+", re.M)


class IngestionError(ValueError):
    """The file cannot be turned into questions."""


@dataclass
class Question:
    number: int
    text: str
    page: int


def extract_pages(data: bytes) -> list[str]:
    """Return the text of each page, rejecting broken or scanned PDFs."""
    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            pages = [page.get_text("text", sort=True) for page in doc]
    except Exception as exc:
        raise IngestionError(f"Unreadable PDF: {exc}") from exc
    if not pages or sum(len(p.strip()) for p in pages) / len(pages) < MIN_CHARS_PER_PAGE:
        raise IngestionError("No text layer (likely scanned). Run OCR first, e.g. ocrmypdf.")
    return pages


def segment(pages: list[str]) -> list[Question]:
    """Split pages into main questions; sub-parts stay with their parent."""
    full = "\n".join(pages)
    starts = list(HEADED.finditer(full))
    if not starts:
        # Why sequential: inside a question, lists and figures also start with
        # numbers. Accepting only 1, 2, 3... filters most of those out.
        expected = 1
        for match in BARE.finditer(full):
            if int(match.group(1)) == expected:
                starts.append(match)
                expected += 1
    offsets, total = [], 0
    for p in pages:
        offsets.append(total)
        total += len(p) + 1
    questions = []
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(full)
        body = " ".join(full[m.end():end].split())
        if body:
            number_at = m.start(1)  # leading blank lines may sit on the previous page
            page = sum(1 for o in offsets if o <= number_at)
            questions.append(Question(int(m.group(1)), body, page))
     # A paper with no numbering but a single "(a)" is one multi-part question.
    if not starts and len(re.findall(r"^\s*\(a\)", full, re.M)) == 1:
        questions.append(Question(1, " ".join(full.split()), 1))
    return questions
