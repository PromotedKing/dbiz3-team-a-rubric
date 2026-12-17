"""BOT FR-016 (D-119 proposed): the chatbot's knowledge base — short Vietnamese entries, each paraphrased from a named,
public medical source (knowledge.json, Pending SME — BOT §10 Q22).

For a general question (FR-006) the best matching entry is
- the answer itself when no LLM key is set (LocalAnswers),
- the reference the LLM is asked to follow when a key is set (it is public text, not the mother's data: BR-001 holds),
and its source is shown under the answer on S-034. No entry is ever used for a symptom, a danger sign or her own data."""
import json
from pathlib import Path

from .classify import has_any

KNOWLEDGE_FILE = Path(__file__).with_name("knowledge.json")


def entries() -> list[dict]:
    return json.loads(Path(KNOWLEDGE_FILE).read_text(encoding="utf-8"))["entries"]


def find(question: str) -> dict | None:
    """The entry whose longest matching word is the longest one found in the question (the most specific topic wins:
    "cá ngừ" before "ăn gì"); None when no entry matches."""
    best, best_len = None, 0
    for e in entries():
        hits = [w for w in e["words"] if has_any(question, [w])]
        if hits and max(len(w) for w in hits) > best_len:
            best, best_len = e, max(len(w) for w in hits)
    return best


def by_id(entry_id: str | None) -> dict | None:
    return next((e for e in entries() if e["id"] == entry_id), None) if entry_id else None
