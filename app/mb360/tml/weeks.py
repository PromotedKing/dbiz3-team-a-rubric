"""S-048 week data: TML FR-003 – FR-006, FR-012, BR-001, BR-003, BR-008; D-04, D-75 (research R1 – R3)."""
import sqlite3
from datetime import date, timedelta

from ..hlt.dashboard import sleep_duration

PREGNANCY_DAYS = 280
FIRST_WEEK, LAST_WEEK = 0, 42          # domain of gestational_week (TML §10 Q14 open)
# FR-004: adjacent weeks prefetched (server side). An entry is reused only while the database has not changed since
# it was built (same connection, same total_changes), so a report or a self-tracked value never shows stale data.
CACHE: dict[tuple[str, int], tuple[tuple[int, int], dict]] = {}
SHORT_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
LONG_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def illustration(week: int):
    if not 4 <= week <= 40:
        return None
    stage = sum(week >= first for first in (6, 8, 10, 13, 16, 21, 28, 36))
    return {"x": (stage % 3) * 50, "y": (stage // 3) * 50}


# D-02 rejected by the Client (22/12/2026, relayed by Hải Anh): the "Size of" line stays on S-048.
# Source: eva.vn, "So sánh sinh động về kích thước của thai nhi qua từng tuần thai..." (05/10/2024, from arttimes.vn),
# read week by week from its 13 pictures on 22/12/2026. A comparison only, not a measurement; content still to be reviewed
# by the hospital. Vietnamese names in docs/ui-label-reference.md.
# (name, picture): the picture is the nearest emoji; 🌿 where none exists.
SIZE_OF: dict[int, tuple[str, str]] = {
    4: ("Poppy seed", "🌱"),
    5: ("Sesame seed", "🌱"),
    6: ("Lentil", "🫘"),
    7: ("Blueberry", "🫐"),
    8: ("Kidney bean", "🫘"),
    9: ("Grape", "🍇"),
    10: ("Kumquat", "🍊"),
    11: ("Fig", "🌿"),
    12: ("Lime", "🍋‍🟩"),
    13: ("Pea pod", "🫛"),
    14: ("Lemon", "🍋"),
    15: ("Apple", "🍏"),
    16: ("Avocado", "🥑"),
    17: ("Turnip", "🌿"),
    18: ("Bell pepper", "🫑"),
    19: ("Tomato", "🍅"),
    20: ("Banana", "🍌"),
    21: ("Carrot", "🥕"),
    22: ("Spaghetti squash", "🍈"),
    23: ("Large mango", "🥭"),
    24: ("Ear of corn", "🌽"),
    25: ("Rutabaga", "🌿"),
    26: ("Scallion", "🌿"),
    27: ("Cauliflower", "🥦"),
    28: ("Large eggplant", "🍆"),
    29: ("Butternut squash", "🎃"),
    30: ("Large cabbage", "🥬"),
    31: ("Coconut", "🥥"),
    32: ("Jicama", "🥔"),
    33: ("Pineapple", "🍍"),
    34: ("Cantaloupe", "🍈"),
    35: ("Honeydew melon", "🍈"),
    36: ("Romaine lettuce", "🥬"),
    37: ("Swiss chard", "🥬"),
    38: ("Leek", "🌿"),
    39: ("Mini watermelon", "🍉"),
    40: ("Small pumpkin", "🎃"),
}


def size_of(week: int) -> tuple[str, str] | None:
    return SIZE_OF.get(week)


def current_week(edd: date, today: date) -> int:
    return (PREGNANCY_DAYS - (edd - today).days) // 7


def rebase(conn: sqlite3.Connection, user_id: str, edd: date) -> None:
    """D-161 (proposed): when the mother changes her due date, her diary entries and the metrics she entered herself move
    to the week their date now falls in, so the Timeline still shows them. Hospital visit data is not touched. No commit."""
    clamp = lambda d: min(max(current_week(edd, d), FIRST_WEEK), LAST_WEEK)
    for diary_id, day in conn.execute("SELECT diary_id, entry_date FROM DIARY_ENTRY WHERE user_id = ?", (user_id,)).fetchall():
        conn.execute("UPDATE DIARY_ENTRY SET gestational_week = ? WHERE diary_id = ?", (clamp(date.fromisoformat(day)), diary_id))
    for record_id, at in conn.execute("SELECT record_id, measured_at FROM HEALTH_METRIC_RECORD WHERE user_id = ? AND visit_id IS NULL",
                                      (user_id,)).fetchall():
        conn.execute("UPDATE HEALTH_METRIC_RECORD SET gestational_week = ? WHERE record_id = ?", (clamp(date.fromisoformat(at[:10])), record_id))


def week_range(edd: date, n: int) -> tuple[date, date]:
    start = edd - timedelta(days=PREGNANCY_DAYS) + timedelta(days=7 * n)
    return start, start + timedelta(days=6)


def day_of_week(edd: date, day: date) -> int:
    """Days past the whole gestational week ("Week 24 + 3 days")."""
    return (PREGNANCY_DAYS - (edd - day).days) % 7


def progress(edd: date, today: date) -> int:
    """Share of the 280 days already passed, 0 – 100 (bar on S-008)."""
    return max(0, min(100, round((PREGNANCY_DAYS - (edd - today).days) * 100 / PREGNANCY_DAYS)))


def trimester(week: int) -> str:
    """Stage of a gestational week: boundaries 0 – 13 / 14 – 27 / 28 – 42 of D-75, Pending SME (TML §10 Q16)."""
    return "First trimester" if week <= 13 else "Second trimester" if week <= 27 else "Third trimester"


def week_days(w: dict, today: date) -> list[dict]:
    """The 7 days of a week for the strip and the "This week" list of S-048 (D-80), oldest first."""
    rows = {d["day"]: d["rows"] for d in w["days"]}
    visits = {v["visit_date"] for v in w["visits"]}
    out = []
    for i in range(7):
        day = w["start"] + timedelta(days=i)
        iso = day.isoformat()
        diary = [e for e in w["diary"] if e["entry_date"] == iso]
        visit = next((v for v in w["visits"] if v["visit_date"] == iso), None)
        fetal = next((r["value"] for r in rows.get(iso, []) if r.get("metric") == "Fetal heart rate"), None)
        out.append({"iso": iso, "num": day.strftime("%d"), "short": SHORT_DAYS[day.weekday()], "long": LONG_DAYS[day.weekday()],
                    "future": day > today, "is_today": day == today, "has_visit": iso in visits, "has_diary": bool(diary),
                    "has_rows": iso in rows, "row_count": len(rows.get(iso, [])),
                    "mood": next((e["mood"] for e in diary if e["mood"]), None), "diary_texts": [e["text"] for e in diary],
                    "thumb": (visit and visit.get("ultrasound_image")) or next((e.get("photo") for e in diary if e.get("photo")), None),
                    "visit_line": ", ".join(x for x in (visit.get("visit_type"), fetal) if x) if visit else None})
    return out


def clear(user_id: str) -> None:
    for key in [k for k in CACHE if k[0] == user_id]:
        del CACHE[key]


def _with_unit(value, unit):
    return f"{value} {unit}" if unit else value


def _build(conn: sqlite3.Connection, user_id: str, edd: date, n: int, current: int) -> dict:
    start, end = week_range(edd, n)
    lo, hi = start.isoformat(), (end + timedelta(days=1)).isoformat()
    days: dict[str, list] = {}
    for r in conn.execute("""SELECT visit_id, metric, value, unit, source, measured_at FROM HEALTH_METRIC_RECORD
                             WHERE user_id = ? AND measured_at >= ? AND measured_at < ? ORDER BY measured_at DESC, metric""",
                          (user_id, lo, hi)):
        value = sleep_duration(r["value"]) if r["metric"] == "Sleep" else _with_unit(r["value"], r["unit"])
        days.setdefault(r["measured_at"][:10], []).append(
            {"visit_id": r["visit_id"], "metric": r["metric"], "value": value, "source": r["source"], "at": r["measured_at"]})
    visits = [dict(v) for v in conn.execute(
        """SELECT visit_id, visit_date, visit_type, ultrasound_image, fetal_length, estimated_fetal_weight, ultrasound_report_date, doctor_note
           FROM VISIT WHERE user_id = ? AND visit_date >= ? AND visit_date < ? ORDER BY visit_date""", (user_id, lo, hi))]
    diary = []
    for e in conn.execute("SELECT * FROM DIARY_ENTRY WHERE user_id = ? AND gestational_week = ? ORDER BY entry_date DESC, rowid DESC", (user_id, n)):
        photos = [r[0] for r in conn.execute("SELECT file FROM DIARY_IMAGE WHERE diary_id = ? ORDER BY sort_order", (e["diary_id"],))]
        diary.append({"diary_id": e["diary_id"], "entry_date": e["entry_date"], "text": e["text"], "mood": e["mood"],
                      "photo": photos[0] if photos else None, "photos": photos})
    messages = [dict(m) for m in conn.execute(
        "SELECT author, text, created_at FROM FAMILY_MESSAGE WHERE user_id = ? AND week = ? ORDER BY created_at", (user_id, n))]
    return {"week": n, "current": current, "start": start, "end": end,
            "prev": n - 1 if n > FIRST_WEEK else None, "next": n + 1 if n < LAST_WEEK else None,
            "days": [{"day": d, "rows": rows} for d, rows in days.items()],     # newest day first (§10 Q17)
            "visits": visits, "diary": diary, "messages": messages}


def previous_fetal_weight(conn: sqlite3.Connection, user_id: str, day: str) -> sqlite3.Row | None:
    """The last estimated weight before a visit, to show the difference (TML BR-003). Length has no difference: early scans
    measure it another way than later ones."""
    return conn.execute("""SELECT estimated_fetal_weight AS g, ultrasound_report_date AS at FROM VISIT WHERE user_id = ? AND visit_date < ?
                           AND estimated_fetal_weight IS NOT NULL AND ultrasound_report_date IS NOT NULL
                           ORDER BY visit_date DESC LIMIT 1""", (user_id, day)).fetchone()


def latest_baby(conn: sqlite3.Connection, user_id: str) -> dict:
    """D-148 (proposed): her newest visit with ultrasound measurements, and the weight before it, for Home and S-023."""
    v = conn.execute("""SELECT * FROM VISIT WHERE user_id = ? AND ultrasound_report_date IS NOT NULL
                        AND (fetal_length IS NOT NULL OR estimated_fetal_weight IS NOT NULL) ORDER BY visit_date DESC LIMIT 1""", (user_id,)).fetchone()
    return {"visit": v, "previous": previous_fetal_weight(conn, user_id, v["visit_date"]) if v else None}


def week_content(conn: sqlite3.Connection, user_id: str, edd: date, n: int, current: int) -> dict:
    """One week, freshly read and not cached (S-105)."""
    return _build(conn, user_id, edd, n, current)


def load_week(conn: sqlite3.Connection, user_id: str, n: int | None, today: date) -> dict | None:
    edd_row = conn.execute("SELECT edd FROM PREGNANCY_PROFILE WHERE user_id = ?", (user_id,)).fetchone()
    if edd_row is None:
        return None
    edd = date.fromisoformat(edd_row[0])
    current = current_week(edd, today)
    n = min(max(current if n is None else n, FIRST_WEEK), LAST_WEEK)
    stamp = (id(conn), conn.total_changes)
    for k in (n - 1, n, n + 1):                     # FR-004: keep the adjacent weeks ready
        if FIRST_WEEK <= k <= LAST_WEEK:
            cached = CACHE.get((user_id, k))
            if cached is None or cached[0] != stamp or cached[1]["current"] != current:
                CACHE[(user_id, k)] = (stamp, _build(conn, user_id, edd, k, current))
    return CACHE[(user_id, n)][1]
