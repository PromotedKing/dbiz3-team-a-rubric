"""On-screen text and the shared app shell (docs/ui-label-reference.md, D-27, D-79).

Templates and routes keep the English labels used in every document. t() looks each label up in the
"UI label reference" table of docs/ui-label-reference.md, the only file with Vietnamese UI text, so the
wording is changed there and nowhere else. A label missing from the table is shown in English and
recorded in MISSING (the tests fail on it).
"""
import re
import secrets
import sqlite3
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path

from jinja2 import BytecodeCache

from . import audit, measuring
from .acc import tour

REF = Path(__file__).resolve().parents[2] / "docs" / "ui-label-reference.md"
MISSING: set[str] = set()
_TRAIL = re.compile(r"\s*\([^()]*\)\s*$")
_FIELD = re.compile(r"\{(\w+)\}")
_VIETNAMESE = re.compile(r"[À-ỹĐđ]")

# 5-tab bar (ui-label-reference §11, D-80): key, label, path under /m/{user_id}/
TABS = (("home", "Home", "home"), ("timeline", "Timeline", "timeline"), ("chatbot", "Chatbot", "chat"),
        ("doctor", "From doctor", "notices"), ("profile", "Profile", "profile"))
# On-screen symptom wording (docs/ui-label-reference.md, D-73); stored values stay as in the schema.
SYMPTOM_LABELS = {
    "Waters breaking or fluid leakage": "Waters breaking / fluid leakage",
    "Severe headache, dizziness or blurred vision": "Severe headache / dizziness / blurred vision",
}
_conn = None
SHOWCASE = False     # mb360.server: phone frame with the side panel on a desktop browser
DATA_SINCE = None    # mb360.server: "YYYY-MM-DD HH:MM" when the database was built fresh at start-up (QA BUG-28, D-124)
LANGUAGE_COOKIE = "mb360_language"
LANGUAGES = {"en", "vi"}
_language = ContextVar("mb360_language", default="vi")


def current_language() -> str:
    return _language.get()


def use_language(value: str | None):
    return _language.set(value if value in LANGUAGES else "vi")


def language_name() -> str:
    return current_language()


def use_connection(conn) -> None:
    """The database behind the tab bar's unread badge."""
    global _conn
    _conn = conn


_STARTED = secrets.token_hex(4)      # the count below starts again with the process


def data_version() -> str:
    """D-206 (proposed): changes whenever a row was written, whoever wrote it, so an open screen knows that it is out of
    date. One connection serves every request, so SQLite's own count is complete; the access log (a page that was only
    looked at) does not count. It says nothing about what changed."""
    return f"{_STARTED}-{_conn.total_changes - audit.rows(_conn)}"


def unread(user_id: str) -> int:
    """Unread notifications of the mother (NOTIFICATION.read_at, ACC FR-025): badge on the "From doctor" tab, one per case (D-115)."""
    from .acc.notices import UNREAD_CARDS
    return _conn.execute(UNREAD_CARDS, (user_id,)).fetchone()[0]


HOTLINE = "0936 245 499"   # Thu Cuc obstetrics on call, 24/24 (benhvienthucuc.vn, given by Hải Anh 27/12/2026; D-216 proposed, BOT Q8)


def newest_notice(user_id: str) -> sqlite3.Row | None:
    """D-213 (proposed): the newest unread notice; its rowid only grows, so an open screen can tell that one came."""
    return _conn.execute("SELECT rowid AS n, title FROM NOTIFICATION WHERE user_id = ? AND read_at IS NULL ORDER BY rowid DESC LIMIT 1", (user_id,)).fetchone()


def answer(user_id: str) -> dict | None:
    """D-210 (proposed): what the dialog of a new answer shows (acc.notices.new_answer)."""
    from .acc.notices import new_answer
    return new_answer(_conn, user_id)


def _pairs(en: str, vi: str):
    """(English, Vietnamese) pairs of one table row: the whole cell, its "(UI: …)" form and each " / " part."""
    ui = None
    m = re.search(r"\(UI: ([^)]*)\)", en)
    if m:
        ui, en = m.group(1), en[:m.start()].strip()
    if _TRAIL.search(en) and not _TRAIL.search(vi):      # notes such as "(D-73)" or "(entity: Watch-Flag)"
        en = _TRAIL.sub("", en)
    if _TRAIL.search(vi) and not _TRAIL.search(en):      # "Mẹ & Bé 360 (tile)"
        vi = _TRAIL.sub("", vi)
    for e in filter(None, (en, ui)):
        yield e, vi
        es, vs = e.split(" / "), vi.split(" / ")
        if len(es) > 1 and len(es) == len(vs):
            yield from zip(es, vs)


def load(path: Path = REF) -> tuple[dict[str, str], list[tuple[re.Pattern, str]], list[tuple[str, str, str]]]:
    """Read every 3-column row under "## UI label reference": exact labels, {field} patterns, conflicts."""
    labels: dict[str, str] = {}
    conflicts = []
    inside = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## UI label reference"
            continue
        cells = [c.strip().replace("**", "") for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if not inside or len(cells) != 3 or set(cells[1]) <= set("-: ") or cells[1] == "English (used in documents)":
            continue
        for en, vi in _pairs(cells[1], cells[2]):
            if en in labels and labels[en] != vi:
                conflicts.append((en, labels[en], vi))
                continue
            labels.setdefault(en, vi)
    patterns = []
    for en, vi in labels.items():
        if _FIELD.search(en):
            rx = "".join(f"(?P<{p}>.+?)" if i % 2 else re.escape(p) for i, p in enumerate(_FIELD.split(en)))
            patterns.append((re.compile(rx + r"\Z"), vi, len(_FIELD.sub("", en))))
    patterns.sort(key=lambda p: -p[2])               # most specific row first: "Report {code} resolved" before "Report {code}"
    return labels, [p[:2] for p in patterns], conflicts


LABELS, PATTERNS, CONFLICTS = load()


def _reverse(labels: dict[str, str]) -> tuple[dict[str, str], list[tuple[re.Pattern, str]]]:
    """Vietnamese -> English, for stored text written in Vietnamese (the demo mother's visits, answers, chat): the English
    page shows it in English, as the Vietnamese page shows English seed text in Vietnamese (19/12/2026, one language per page)."""
    exact: dict[str, str] = {}
    patterns = []
    for en, vi in labels.items():
        if not _VIETNAMESE.search(_FIELD.sub("", vi)):              # "{a}/{b}" or "mmHg": not Vietnamese text, leave it
            continue
        if _FIELD.search(vi) and sorted(_FIELD.findall(vi)) == sorted(_FIELD.findall(en)):
            rx = "".join(f"(?P<{p}>.+?)" if i % 2 else re.escape(p) for i, p in enumerate(_FIELD.split(vi)))
            patterns.append((re.compile(rx + r"\Z"), en, len(_FIELD.sub("", vi))))
        elif not _FIELD.search(vi) and vi != en:
            exact.setdefault(vi, en)
    patterns.sort(key=lambda p: -p[2])
    return exact, [p[:2] for p in patterns]


REVERSE, REVERSE_PATTERNS = _reverse(LABELS)


def t(text, **fields) -> str:
    """Render an English source label in the selected language."""
    if text is None or text == "":
        return ""
    s = str(text)
    if current_language() == "en":
        if s in LABELS:
            return s.format(**fields) if fields else s
        if fields:
            MISSING.add(s)
            return s.format(**fields)
        if any(rx.match(s) for rx, _ in PATTERNS):
            return s
        MISSING.add(s)
        return s
    if fields:
        if s not in LABELS:
            MISSING.add(s)
        return LABELS.get(s, s).format(**fields)
    if s in LABELS:
        return LABELS[s]
    for rx, vi in PATTERNS:
        m = rx.match(s)
        if m:
            return vi.format(**{k: LABELS.get(v, v) for k, v in m.groupdict().items()})
    MISSING.add(s)
    return s


def t_list(text: str | None) -> str:
    """A ", "-joined list of labels (symptoms on S-029, S-061, S-064)."""
    return ", ".join(t(p) for p in text.split(", ")) if text else ""


def t_known(text: str | None) -> str:
    """Stored text that may be a fixed system message (chatbot decline, notification title): translated only if it is a label.
    Values inside a {field} row are translated too; anything else is shown as stored and is not a missing label."""
    if not text:
        return ""
    if "\n" in text:                                         # a multi-line answer: each line on its own
        return "\n".join(t_known(line) for line in text.split("\n"))
    bullet = re.match(r"([-*•+–]\s+)(.+)\Z", text)            # "- a task" keeps its bullet
    if bullet:
        return bullet.group(1) + t_known(bullet.group(2))
    if current_language() == "en":
        if text in REVERSE:
            return REVERSE[text]
        for rx, en in REVERSE_PATTERNS:
            m = rx.match(text)
            if m:
                return en.format(**m.groupdict())
        return text
    if text in LABELS:
        return LABELS[text]
    parts = text.split(", ")
    if len(parts) > 1 and all(p in LABELS for p in parts):   # a list of symptoms (QA BUG-23): not "{a} of {b}" on the whole line
        return ", ".join(LABELS[p] for p in parts)
    for rx, vi in PATTERNS:
        m = rx.match(text)
        if m:
            return vi.format(**{k: t_known(v) for k, v in m.groupdict().items()})
    return text


def t_parts(text: str | None) -> str:
    """A stored " · "-joined line (notification subtitle), each part through t_known."""
    return " · ".join(t_known(p) for p in text.split(" · ")) if text else ""


def _chatbot_engine() -> str:
    from .bot import llm
    name = llm.describe()
    return {"local": t("built-in answers (GROQ_API_KEY or GEMINI_API_KEY not set)"), "fake": t("sample answers")}.get(name, name)


def display_name(name: str | None) -> str:
    """Strip fixture padding added by generate_seed.py (S06: full_name up to 100 chars).

    Returns the real display name by cutting everything from ' sample text' onward.
    Safe to call with None.
    """
    if not name:
        return name or ""
    return name.split(" sample text", 1)[0]


def initials(full_name: str) -> str:
    name = display_name(full_name)
    parts = name.split()
    return (parts[0][0] + parts[-1][0]).upper() if len(parts) > 1 else name[:2].upper()


def dmy(d) -> str:
    """D-27: dd/mm/yyyy, from a date or a "YYYY-MM-DD…" text."""
    if not d:
        return ""
    if hasattr(d, "strftime"):
        return d.strftime("%d/%m/%Y")
    return datetime.strptime(str(d)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")


def show_time(text: str | None) -> str:
    """D-27: dd/mm/yyyy · HH:mm, from a "YYYY-MM-DD HH:MM" text."""
    return datetime.strptime(text, "%Y-%m-%d %H:%M").strftime("%d/%m/%Y · %H:%M") if text else ""


class _Compiled(BytecodeCache):
    """D-207 (proposed): each module has its own Jinja environment; a template compiled by one serves the others."""

    def __init__(self):
        self.kept: dict[tuple[str, str], object] = {}

    def load_bytecode(self, bucket) -> None:
        bucket.code = self.kept.get((bucket.key, bucket.checksum))

    def dump_bytecode(self, bucket) -> None:
        self.kept[bucket.key, bucket.checksum] = bucket.code


COMPILED = _Compiled()


def warm(templates) -> None:
    """D-207 (proposed): compile every page before the first visitor asks for it (up to 0.4 s per page on a laptop)."""
    for name in templates.env.list_templates(extensions=["html"]):
        templates.env.get_template(name)


def install(templates) -> None:
    """Give a Jinja2Templates instance the label lookup, the shared formats and the shell helpers."""
    env = templates.env
    env.bytecode_cache = COMPILED
    env.globals.update(_=t, TABS=TABS, initials=initials, display_name=display_name, unread=unread, newest_notice=newest_notice, HOTLINE=HOTLINE, MEASURE=measuring, answer=answer, showcase=lambda: SHOWCASE, TOUR=tour,
                       data_since=lambda: DATA_SINCE, chatbot_engine=_chatbot_engine, language=language_name, data_version=data_version)
    env.filters.update(symptom_label=lambda s: SYMPTOM_LABELS.get(s, s), t=t, t_list=t_list, t_known=t_known, t_parts=t_parts, dmy=dmy, show_date=dmy, show_time=show_time, display_name=display_name)
