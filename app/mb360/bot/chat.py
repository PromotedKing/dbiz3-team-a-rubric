"""BOT FR-001 – FR-004, FR-007 – FR-010, BR-001, BR-002, D-34, D-67 (research R3, R4).

The context passed to the LLM holds only the earlier question / answer pairs of this conversation and the
gestational week — never anything from the medical record (BR-001)."""
import json
import re
import sqlite3
import uuid
from datetime import date, datetime, timedelta

from ..alr import cases
from ..alr.reports import gestational_week
from . import classify, guard, knowledge, lookup

DB_TIME = "%Y-%m-%d %H:%M"
MAX_LEN = 500   # D-46
ANSWER_MAX = 500   # the schema holds every CHAT_MESSAGE.text to 500 characters; the limit for answers is open (DM-36)
HANDOFF_TEXT = "This needs a proper consultation. It will be sent to a nurse if you agree"
DECLINE_TEXT = ("I can only help with pregnancy, prenatal care, nutrition and postpartum wellness. "
                "Could you ask me a pregnancy question?")   # wording open (BOT §10 Q13); kept for messages stored before D-116
DECLINE_TEXT_WARM = ("I'd love to chat, Mom, but I can only help with your pregnancy, prenatal care, nutrition, "
                     "postpartum wellness and how you are feeling. Is there something on your mind about that?")   # D-116 (proposed); §10 Q13 stays open
TALK_FALLBACK = "I'm listening, Mom. Tell me more if you like. If it feels like too much, a nurse can listen too."   # D-117: a held talk answer


HOTLINE = "1900 xxxx"   # placeholder (BOT §10 Q8)
SMALL_TALK = {          # D-95 (proposed): fixed replies, shown through the label table (no LLM)
    "greeting": "Hello, Mom! I can answer general questions about pregnancy and read your data in this app. What would you like to ask?",
    "thanks": "You're welcome, Mom! Ask me anytime.",
    "identity": ("I am the pregnancy assistant of Mother & Baby 360. I answer general questions about pregnancy and read your "
                 "data in this app; I do not diagnose and do not replace your doctor."),
    "bye": "Goodbye, Mom! Take care of yourself and the baby.",
    "unclear": "Could you ask the whole question again, Mom? For example: “What was my last blood pressure?”",
    # D-117 (proposed): the baby's sex is never guessed; telling it before birth is not allowed in Vietnam (Pending SME / Client)
    "fetal_sex": ("I can't guess the baby's sex, Mom. In Vietnam the baby's sex is not told before birth, to prevent sex "
                  "selection. Boy or girl, a healthy pregnancy is what matters most, and I'm here for both of you."),
    # D-111 (proposed): "/help", "what can I ask?" — the stored text; S-034 shows it as a guide with tappable examples (HELP_GUIDE)
    "help": ("I can help in 3 ways: 1) answer general questions about pregnancy, nutrition, exercise, sleep and postpartum care; "
             "2) read your data in this app: readings, visits, appointments, gestational week, diary and messages from your care team; "
             "3) send a question about your own health to a nurse. I do not diagnose, prescribe or book appointments."),
}
HELP_TEXT = SMALL_TALK["help"]
# D-111: the guide under the help reply on S-034 — (heading, what it covers, example questions the mother can tap).
# Every example is classified as its group says (tests/unit/test_bot_help.py); none of them opens a nurse case.
HELP_GUIDE = (
    ("Pregnancy questions", "General knowledge on pregnancy, nutrition, exercise, sleep, breastfeeding and postpartum care.",
     ("How much water should I drink each day during pregnancy?", "Should I exercise?", "Trouble sleeping during pregnancy")),
    ("Your data in this app", "I repeat what the app holds and do not assess it: readings, visits, appointments, gestational week, "
     "diary and messages from your doctor and nurse.",
     ("What was my last blood pressure?", "How has my weight changed this week?", "When is my next appointment?",
      "What is my due date?", "What were the results of my last visit?", "What instructions did my doctor give me?")),
    ("Ask a nurse", "When you ask about your own health or a symptom, I do not answer it myself: I offer to send your question to a nurse.",
     ()),
)
HOSPITAL_TEXT = ("For prices, packages, insurance, addresses and opening hours of Thu Cuc Hospital, please see the TCI app "
                 "or call {hotline}.")   # D-95: no hospital data in the app yet, so never guessed by the LLM
# D-118 (proposed): the weekly check-in (FR-015) — mood: (the mother's message, the chatbot's reply); team draft, Pending SME
CHECK_IN_QUESTION = "How are you feeling this week, Mom?"
CHECK_IN = {
    "good": ("This week I feel: happy and well",
             "That's lovely to hear, Mom! Keep the little routines that help you. Is there anything you'd like to ask or share this week?"),
    "okay": ("This week I feel: okay",
             "Thank you for telling me, Mom. If anything is on your mind this week, I'm here to listen or answer a pregnancy question."),
    "tired": ("This week I feel: tired",
              "Feeling tired is common in pregnancy, Mom. Try to rest when you can, eat regular meals and drink enough water. "
              "If the tiredness comes with dizziness, headache, swelling or shortness of breath, tell a nurse."),
    "low": ("This week I feel: sad or worried",
            "I'm sorry you're feeling this way, Mom. You don't have to carry it alone: would you like to tell me what's on your mind? "
            "Talking with your husband, family or a nurse can help too."),
}
REPEAT_MINUTES = 0   # D-90 as changed by D-121 (proposed, QA BUG-06): only the same minute is a double send (two taps, two tabs)


class ChatError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


class AlreadyAsked(ChatError):
    """D-90: the mother sent this question a moment ago (another tab or device): show that conversation, store nothing."""
    def __init__(self, conversation_id: str):
        super().__init__(303, "Already asked")
        self.conversation_id = conversation_id


def danger_of(row) -> bool:
    """D-101 (proposed): the danger flag of a mother's question as stored when it was classified (parsed_intent "danger").
    Rows stored before 17/11/2026 have no flag: classified again from their text, as S-034 did until then."""
    if not row or not row["is_risk"]:
        return False
    parsed = json.loads(row["parsed_intent"]) if row["parsed_intent"] else {}
    return bool(parsed["danger"]) if "danger" in parsed else classify.classify(row["text"])["danger"]


def _key(text: str) -> str:
    """The question as compared for D-90: lower case, without accents and punctuation."""
    return " ".join(re.findall(r"\w+", classify.plain(text or "")))


def _asked_just_now(conn, user_id: str, text: str, at: str) -> str | None:
    """The conversation where the mother sent the same question in the last REPEAT_MINUTES (0 = this minute), or None
    (D-90). Never used for a question that needs a nurse: asked again, it always gets the hand-off card again (BUG-06)."""
    since = (datetime.strptime(at, DB_TIME) - timedelta(minutes=REPEAT_MINUTES)).strftime(DB_TIME)
    rows = conn.execute("""SELECT m.text, m.conversation_id FROM CHAT_MESSAGE m JOIN CONVERSATION v ON v.conversation_id = m.conversation_id
                           WHERE v.user_id = ? AND m.sender = 'Mother' AND m.sent_at >= ?
                           ORDER BY m.sent_at DESC, m.rowid DESC""", (user_id, since)).fetchall()
    key = _key(text)
    return next((r["conversation_id"] for r in rows if _key(r["text"]) == key), None)


def _open_case_for_same_question(conn, user_id: str, text: str) -> str | None:
    """D-90: an open Chatbot case of this mother opened from the same question (BOT §10 Q11)."""
    rows = conn.execute("""SELECT c.case_id, m.text FROM CARE_CASE c JOIN CHAT_MESSAGE m ON m.message_id = c.chat_message_id
                           WHERE c.user_id = ? AND c.case_source = 'Chatbot' AND c.status <> 'Resolved'
                           ORDER BY c.created_at DESC""", (user_id,)).fetchall()
    key = _key(text)
    return next((r["case_id"] for r in rows if _key(r["text"]) == key), None)


def _week(conn, user_id: str, now: datetime) -> int | None:
    row = conn.execute("SELECT edd FROM PREGNANCY_PROFILE WHERE user_id = ?", (user_id,)).fetchone()
    return gestational_week(date.fromisoformat(row[0]), now.date()) if row else None


def _earlier(conn, conversation_id: str) -> list[dict]:
    """Earlier general question / answer pairs of the conversation (FR-003, D-67)."""
    msgs = conn.execute("SELECT sender, text, parsed_intent FROM CHAT_MESSAGE WHERE conversation_id = ? ORDER BY sent_at, rowid",
                        (conversation_id,)).fetchall()
    pairs, pending = [], None
    for m in msgs:
        if m["sender"] == "Mother":
            intent = json.loads(m["parsed_intent"]).get("intent") if m["parsed_intent"] else None
            pending = m["text"] if intent in ("general", "talk") else None      # D-117: talk turns carry the conversation
        elif pending is not None:
            pairs.append({"question": pending, "answer": m["text"]})
            pending = None
    return pairs


def fit(answer: str, limit: int = ANSWER_MAX) -> str:
    """An LLM answer cut to the stored limit at the end of a sentence (or a word), so it can always be saved."""
    answer = answer.replace("**", "").strip()
    if len(answer) <= limit:
        return answer
    cut = answer[:limit - 1]
    end = max(cut.rfind(c) for c in ".!?\n")
    return cut[:end + 1].strip() if end >= limit // 2 else cut[:cut.rfind(" ")].rstrip(",;:") + "…"


def _message(conn, conversation_id, sender, text, at, intent=None, is_risk=0, extra=None) -> str:
    mid = str(uuid.uuid4())
    parsed = {"intent": intent, **(extra or {})} if intent else None
    conn.execute("""INSERT INTO CHAT_MESSAGE (message_id, conversation_id, sender, text, parsed_intent, is_risk, handoff_choice, sent_at)
                    VALUES (?, ?, ?, ?, ?, ?, NULL, ?)""",
                 (mid, conversation_id, sender, text, json.dumps(parsed, ensure_ascii=False) if parsed else None, is_risk, at))
    return mid


def _companion() -> dict:
    return classify._lists().get("companion") or {}


def _recent_texts(conn, user_id: str, now: datetime) -> list[str]:
    """The mother's own messages of the last hours (keywords.json → danger_clusters), for the danger clusters (D-117)."""
    hours = (classify._lists().get("danger_clusters") or {}).get("hours", 48)
    since = (now - timedelta(hours=hours)).strftime(DB_TIME)
    return [r[0] for r in conn.execute("""SELECT m.text FROM CHAT_MESSAGE m JOIN CONVERSATION v ON v.conversation_id = m.conversation_id
                                          WHERE v.user_id = ? AND m.sender = 'Mother' AND m.sent_at >= ?""", (user_id, since))]


def low_mood_days(conn, user_id: str, now: datetime) -> set[str]:
    """D-117 / D-118 (proposed): the days of the last window on which the mother said she felt low (talk or check-in)."""
    since = (now - timedelta(days=_companion().get("low_mood_window_days", 14))).strftime(DB_TIME)
    days = set()
    for r in conn.execute("""SELECT m.sent_at, m.parsed_intent FROM CHAT_MESSAGE m JOIN CONVERSATION v ON v.conversation_id = m.conversation_id
                             WHERE v.user_id = ? AND m.sender = 'Mother' AND m.sent_at >= ? AND m.parsed_intent IS NOT NULL""", (user_id, since)):
        if json.loads(r["parsed_intent"]).get("mood") == "low":
            days.add(r["sent_at"][:10])
    return days


def _low_for_long(conn, user_id: str, now: datetime) -> bool:
    """Low today and on enough other days of the window → the nurse offer instead of a talk answer (D-117, Pending SME)."""
    return len(low_mood_days(conn, user_id, now) | {now.strftime("%Y-%m-%d")}) >= _companion().get("low_mood_days", 3)


def check_in_due(conn, user_id: str, now: datetime) -> bool:
    """D-118 (proposed): no weekly check-in answered in the last days (FR-015)."""
    since = (now - timedelta(days=_companion().get("check_in_days", 7))).strftime(DB_TIME)
    for (parsed,) in conn.execute("""SELECT m.parsed_intent FROM CHAT_MESSAGE m JOIN CONVERSATION v ON v.conversation_id = m.conversation_id
                                     WHERE v.user_id = ? AND m.sender = 'Mother' AND m.sent_at >= ? AND m.parsed_intent IS NOT NULL""",
                                  (user_id, since)):
        if "check_in" in json.loads(parsed):
            return False
    return True


def prepare(conn: sqlite3.Connection, user_id: str, conversation_id: str | None, text: str, now: datetime) -> dict:
    """Checks the question and reads what the answer needs. `context` is set only for a general question (BR-002):
    it is all that goes to the LLM service (BR-001)."""
    text = (text or "").strip()
    if not text:
        raise ChatError(422, "Type your question.")
    if len(text) > MAX_LEN:
        raise ChatError(422, f"At most {MAX_LEN} characters.")
    if conversation_id and conn.execute("SELECT 1 FROM CONVERSATION WHERE conversation_id = ? AND user_id = ?",
                                        (conversation_id, user_id)).fetchone() is None:
        raise ChatError(404, "Unknown conversation")
    kind = classify.classify(text, _recent_texts(conn, user_id, now))           # D-117: signs named earlier count too
    if kind["category"] == "talk" and kind.get("mood") == "low" and _low_for_long(conn, user_id, now):
        kind = {"category": "needs_nurse", "danger": False, "reason": "low_mood", "mood": "low"}   # D-117: low on several days
    earlier = None if kind["category"] == "needs_nurse" else _asked_just_now(conn, user_id, text, now.strftime(DB_TIME))
    if earlier:                                    # D-90 / D-121: a double send of a question that needs no nurse
        raise AlreadyAsked(earlier)
    if conversation_id and kind["category"] in ("general", "out_of_scope", "small_talk") and kind.get("reply") != "help":   # D-95
        prev = conn.execute("""SELECT parsed_intent FROM CHAT_MESSAGE WHERE conversation_id = ? AND sender = 'Mother'
                               ORDER BY sent_at DESC, rowid DESC LIMIT 1""", (conversation_id,)).fetchone()
        kind = classify.follow_up(text, json.loads(prev[0]) if prev and prev[0] else None, kind) or kind
    if kind["category"] == "out_of_scope" and classify.unclear_follow_up(text):
        kind = {"category": "small_talk", "danger": False, "reply": "unclear"}
    week = _week(conn, user_id, now)
    context = lookup_answer = None
    fixed = (SMALL_TALK[kind["reply"]] if kind["category"] == "small_talk"
             else HOSPITAL_TEXT.format(hotline=HOTLINE) if kind["category"] == "hospital_info" else None)
    if kind["category"] in ("general", "talk"):
        context = {"gestational_week": week, "earlier": _earlier(conn, conversation_id) if conversation_id else []}
        if kind["category"] == "talk":
            context["mode"] = "talk"                                              # FR-013: the companion prompt (BOT BR-007)
        else:
            reference = knowledge.find(text)                   # FR-016 (D-119 proposed): the sourced entry the answer follows
            if reference:
                context["reference"] = reference
                kind = {**kind, "source": reference["id"]}
    elif kind["category"] == "lookup":                                            # FR-012: built here, no LLM (BR-006)
        lookup_answer = lookup.answer(conn, user_id, kind["lookup"], now)
    return {"user_id": user_id, "conversation_id": conversation_id, "text": text, "kind": kind, "week": week,
            "at": now.strftime(DB_TIME), "context": context, "lookup_answer": lookup_answer, "fixed": fixed}


def ask(conn: sqlite3.Connection, user_id: str, conversation_id: str | None, text: str, now: datetime, client) -> str:
    q = prepare(conn, user_id, conversation_id, text, now)
    return save(conn, q, client.answer(q["text"], q["context"]) if q["context"] is not None else None, client)


def save(conn: sqlite3.Connection, q: dict, answer: str | None, client) -> str:
    """Stores the question and the chatbot's reply in one transaction; returns the conversation."""
    user_id, conversation_id, text, kind, week, at = q["user_id"], q["conversation_id"], q["text"], q["kind"], q["week"], q["at"]
    earlier = None if kind["category"] == "needs_nurse" else _asked_just_now(conn, user_id, text, at)   # another tab (D-90)
    if earlier:
        return earlier
    try:
        if conversation_id is None:
            conversation_id = str(uuid.uuid4())
            conn.execute("INSERT INTO CONVERSATION (conversation_id, user_id, current_session_data) VALUES (?, ?, NULL)",
                         (conversation_id, user_id))
        turns = len(_earlier(conn, conversation_id))
        extra = dict(kind.get("lookup") or ({"danger": kind["danger"]} if kind["category"] == "needs_nurse" else {}))   # D-101
        extra.update({x: kind[x] for x in ("reason", "mood", "cluster", "source") if kind.get(x)})               # D-117, D-119
        _message(conn, conversation_id, "Mother", text, at, kind["category"], 1 if kind["category"] == "needs_nurse" else 0, extra or None)
        if q.get("fixed"):
            _message(conn, conversation_id, "Chatbot", q["fixed"], at)               # D-95: small talk, hospital information
        elif kind["category"] == "lookup":
            _message(conn, conversation_id, "Chatbot", fit(q["lookup_answer"]), at)   # FR-012; not an AI answer, so no AI_RESPONSE_LOG
        elif kind["category"] == "needs_nurse":
            _message(conn, conversation_id, "Chatbot", HANDOFF_TEXT, at)          # FR-007: no case yet (D-34)
        elif kind["category"] == "out_of_scope":
            _message(conn, conversation_id, "Chatbot", DECLINE_TEXT_WARM, at)     # FR-010, D-116
        else:
            held = guard.check(answer, talk=kind["category"] == "talk")           # output check (§10 Q16; D-117 for talk)
            fallback = TALK_FALLBACK if kind["category"] == "talk" else guard.FALLBACK_TEXT
            _message(conn, conversation_id, "Chatbot", fallback if held else fit(answer), at)
            entry = {"client": getattr(client, "name", "unknown"), "model": getattr(client, "model", None),
                     "output_check": held or "passed", "shown": "fallback" if held else "answer"}
            conn.execute("INSERT INTO AI_RESPONSE_LOG (log_id, conversation_id, ai_response_data, audit_log_entry) VALUES (?, ?, ?, ?)",
                         (str(uuid.uuid4()), conversation_id, answer, json.dumps(entry)))
        conn.execute("UPDATE CONVERSATION SET current_session_data = ? WHERE conversation_id = ?",
                     (json.dumps({"gestational_week": week, "earlier_turns": turns}), conversation_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return conversation_id


def check_in(conn: sqlite3.Connection, user_id: str, conversation_id: str | None, mood: str, now: datetime) -> str:
    """FR-015 (D-118 proposed): the mother answers the weekly check-in with one tap. Stored as her message (parsed_intent
    "check_in": mood) and a fixed reply; no LLM. "Sad or worried" on enough days of the window gets the nurse offer (D-117)."""
    if mood not in CHECK_IN:
        raise ChatError(422, "Unknown choice")
    if conversation_id and conn.execute("SELECT 1 FROM CONVERSATION WHERE conversation_id = ? AND user_id = ?",
                                        (conversation_id, user_id)).fetchone() is None:
        raise ChatError(404, "Unknown conversation")
    at = now.strftime(DB_TIME)
    said, reply = CHECK_IN[mood]
    extra = {"check_in": mood, **({"mood": "low"} if mood == "low" else {})}
    escalate = mood == "low" and _low_for_long(conn, user_id, now)
    try:
        if conversation_id is None:
            conversation_id = str(uuid.uuid4())
            conn.execute("INSERT INTO CONVERSATION (conversation_id, user_id, current_session_data) VALUES (?, ?, NULL)",
                         (conversation_id, user_id))
        if escalate:
            _message(conn, conversation_id, "Mother", said, at, "needs_nurse", 1, {"danger": False, "reason": "low_mood", **extra})
            _message(conn, conversation_id, "Chatbot", HANDOFF_TEXT, at)
        else:
            _message(conn, conversation_id, "Mother", said, at, "check_in", 0, extra)
            _message(conn, conversation_id, "Chatbot", reply, at)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return conversation_id


def handoff(conn: sqlite3.Connection, user_id: str, message_id: str, choice: str, now: datetime, share: str = "chat") -> str | None:
    """FR-008 (connect → Chatbot case through ALR FR-021) / FR-009 (decline → no case). D-117 (proposed): `share` =
    "question" sends only this message to the nurse instead of the whole conversation (D-78); kept in parsed_intent."""
    m = conn.execute("""SELECT m.* FROM CHAT_MESSAGE m JOIN CONVERSATION v ON v.conversation_id = m.conversation_id
                        WHERE m.message_id = ? AND v.user_id = ?""", (message_id, user_id)).fetchone()
    if m is None or m["sender"] != "Mother" or not m["is_risk"]:
        raise ChatError(404, "No hand-off offer for this message")
    if m["handoff_choice"] is not None:
        raise ChatError(409, "A choice was already made for this question")
    if choice not in ("connect", "decline"):
        raise ChatError(422, "Unknown choice")
    try:
        conn.execute("UPDATE CHAT_MESSAGE SET handoff_choice = ? WHERE message_id = ?",
                     ("Connect to nurse" if choice == "connect" else "No thanks", message_id))
        if choice == "connect" and share == "question":
            parsed = json.loads(m["parsed_intent"]) if m["parsed_intent"] else {}
            conn.execute("UPDATE CHAT_MESSAGE SET parsed_intent = ? WHERE message_id = ?",
                         (json.dumps({**parsed, "share": "question"}, ensure_ascii=False), message_id))
        case_id = None
        if choice == "connect":                 # D-90: one open case per question, even when asked again in another tab
            case_id = _open_case_for_same_question(conn, user_id, m["text"]) or cases.open_chatbot_case(conn, user_id, message_id, now)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return case_id
