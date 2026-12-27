"""What is taken out of the words of a call before they go to the AI service, and how its answer is read (D-219, proposed)."""
import json
import re
import sqlite3
import unicodedata

from .. import ui
from ..bot import classify, llm

_NUMBER = re.compile(r"\d+(?:[.,/]\d+)*")
_WORDS = "không|một|mốt|hai|ba|bốn|tư|năm|lăm|sáu|bảy|bẩy|tám|chín"
_SPOKEN = re.compile(rf"(?<!\w)(?:{_WORDS})(?:[\s,.\[?\]-]+(?:{_WORDS})){{7,}}(?!\w)", re.IGNORECASE)      # a phone number read aloud
_LONG = re.compile(r"\+?\d(?:(?:[ .-]{0,2}|\n(?:\[\?\] )?)\d){7,}")                                                      # phone, identity card, insurance
_CODE = re.compile(r"(?<!\w)[A-Z]{2,3}[\s-]?\d{4,}(?!\w)", re.IGNORECASE)
_DATE = re.compile(r"(?<!\d)\d{1,2}[/.-]\d{1,2}[/.-]\d{4}(?!\d)")
_CALLED = r"(?:tên|em|mình|chị|cô|bạn|mẹ|bé|là|dạ|vâng)"


def helper(method: str):
    """The AI service, when the one switched on can do this ("complete" or "transcribe"); None otherwise."""
    client = llm.get_client()
    return client if hasattr(client, method) else None


def without_name(text: str, full: str, token: str, alone: bool = True) -> str:
    """The full name, in any case. `alone`: the given name too, written as a name — a capital inside a sentence, or after
    "tên (em) là". shortcut: at the start of a sentence "Mai" stays, because it also means "tomorrow"; a name-finding
    model would be needed to tell them apart."""
    words = ui.display_name(full).split()
    if not words:
        return text
    if len(words) > 1:
        text = re.sub(r"(?<!\w)" + r"\s+".join(map(re.escape, words)) + r"(?!\w)", token, text, flags=re.IGNORECASE)
    if alone:
        given = re.escape(words[-1])
        text = re.sub(rf"(?<!\w)(tên(?:\s+{_CALLED}){{0,3}})\s+{given}(?!\w)", rf"\1 {token}", text, flags=re.IGNORECASE)
        text = re.sub(rf"(?<=[\w,\]])(\s+){given.capitalize()}(?!\w)", rf"\1{token}", text)
    return text


def mask(conn: sqlite3.Connection, user_id: str, text: str) -> str:
    """Without the mother's name, date of birth, record code, phone number, long numbers, full dates and the staff's names.
    What she says about other people (a husband's name, an address) cannot be found this way: spec-CLI §10."""
    text = unicodedata.normalize("NFC", text or "")
    her = conn.execute("SELECT full_name, date_of_birth, record_code FROM USER_ACCOUNT WHERE user_id = ?", (user_id,)).fetchone()
    if her["record_code"]:
        text = re.sub(re.escape(her["record_code"]), "[mã]", text, flags=re.IGNORECASE)
    text = _DATE.sub("[ngày]", _CODE.sub("[mã]", text))
    if her["date_of_birth"]:
        y, m, d = her["date_of_birth"][:10].split("-")
        text = re.sub(rf"(?<!\d)0?{int(d)}\s+tháng\s+0?{int(m)}(?:\s+năm\s+{y})?(?!\d)|(?<!\d){y}(?!\d)", "[ngày sinh]", text, flags=re.IGNORECASE)
    text = _SPOKEN.sub("[số]", _LONG.sub("[số]", text))
    text = without_name(text, her["full_name"], "[mẹ]")
    for (name,) in conn.execute("SELECT full_name FROM STAFF"):
        text = without_name(text, name, "[nhân viên]", alone=False)
    return text


def read(answer: str) -> dict:
    """The JSON object in the answer. ValueError when there is none."""
    start, end = answer.find("{"), answer.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in the answer")
    data = json.loads(answer[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("no JSON object in the answer")
    return data


def items(data: dict, section: str, most: int = 8) -> list[dict]:
    """The usable lines of one section: objects with a text, no longer than a line of a note."""
    rows = data.get(section)
    out = []
    for row in rows if isinstance(rows, list) else []:
        text = row.get("text") if isinstance(row, dict) else None
        if isinstance(text, str) and text.strip():
            out.append(row | {"text": " ".join(text.split())[:300]})
    return out[:most]


def numbers(text: str) -> set[str]:
    """Every number, with the parts of "140/90"; "4,8" and "4.8" are the same."""
    found = {n.replace(",", ".") for n in _NUMBER.findall(text)}
    return found | {part for n in found for part in n.split("/")}


def says_alert(text: str) -> bool:
    """Hard rule 7: "Cảnh báo" is the app's own word for a report above the threshold, never the AI's."""
    return classify.has_any(text, ["cảnh báo", "alert"])
