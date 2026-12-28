"""BOT routes — specs/008-bot-chat/contracts/http-routes.md (S-031, S-032 – S-034)."""
import json
import logging
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from .. import clock, moods, serial, ui
from ..acc import notices
from . import chat, classify, guard, knowledge, llm, lookup, pace

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))
ui.install(TEMPLATES)
SUGGESTED = ("What can the chatbot do?",                                               # D-111 (proposed): opens the help guide
             "Trouble sleeping during pregnancy", "Should I exercise?", "Leg cramps")   # Màn 11
LOG = logging.getLogger("mb360.bot")
HOTLINE = chat.HOTLINE   # D-216 (proposed; BOT §10 Q8)
NURSE_CHIP = "I want to talk to a nurse"     # D-117: a talk bubble's way to the nurse offer (a nurse request, D-93)
def actions(user_id: str, text: str, kind: str, danger: bool, reason: str | None, mood: str | None = None) -> list[tuple[str, str]]:
    """FR-014 (D-116 proposed): next steps under a bubble — report a reading when the message names one (or a sign
    measured at home), book a check-up after a symptom or when the message speaks of a visit. Never under a danger
    notice (the hotline and the nurse come first) nor under distress (the nurse listens first).
    D-152 (proposed): after a talk too — a reading she names, and her diary after everyday life or a happy moment
    (not after a low mood: the nurse chip comes first there)."""
    if danger or reason in ("distress", "low_mood") or kind not in ("handoff", "answer", "talk"):
        return []
    cues = (classify._lists().get("companion") or {}).get("actions", {})
    out = []
    if classify.has_any(text, cues.get("report", [])):
        out.append(("Report a reading", f"/m/{user_id}/report"))
    if kind == "talk" and mood in ("life", "positive"):
        out.append(("Write in my diary", f"/m/{user_id}/diary/new"))   # TML FR-009: her own words, mood and photos
    if kind == "handoff" or classify.has_any(text, cues.get("booking", [])):
        out.append(("Book a check-up", f"/m/{user_id}/appointments"))   # S-106 hands off to TCI booking (D-88)
    return out


def register(app: FastAPI, conn: sqlite3.Connection) -> None:
    asked = pace.Pace()

    def mother(user_id: str) -> sqlite3.Row:
        row = conn.execute("SELECT * FROM USER_ACCOUNT WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Unknown mother")
        return row

    def case_of(question) -> dict | None:
        """D-115 (proposed): the case opened from this question, with its status and the latest staff answer, so the
        hand-off card follows the case instead of saying "sent to a nurse" for ever."""
        if question["handoff_choice"] != "Connect to nurse":
            return None
        row = conn.execute("SELECT case_id, status FROM CARE_CASE WHERE chat_message_id = ?", (question["message_id"],)).fetchone()
        if row is None:
            return None
        resp = notices.latest_response(conn, row["case_id"])
        text = "\n".join(x for x in (resp["template_text"], resp["custom_text"]) if x) if resp else ""
        return {"case_id": row["case_id"], "status": row["status"], "resp": resp, "comment": notices.parse_response(text)["comment"]}

    def bubbles(conversation_id: str, user_id: str) -> list[dict]:
        rows = conn.execute("SELECT * FROM CHAT_MESSAGE WHERE conversation_id = ? ORDER BY sent_at, rowid", (conversation_id,)).fetchall()
        out, last_q, talks = [], None, 0
        companion = classify._lists().get("companion") or {}
        late_from, late_to = companion.get("late_hours", [23, 5])
        for m in rows:
            if m["sender"] == "Mother":
                parsed = json.loads(m["parsed_intent"]) if m["parsed_intent"] else {}
                last_q = {"row": m, "intent": parsed.get("intent"), "parsed": parsed,
                          "danger": chat.danger_of(m)}                     # stored when classified (D-101)
                out.append({"kind": "question", "m": m, "check_in": "check_in" in parsed})   # D-118: a check-in tap, shown translated
            else:
                kind = {"needs_nurse": "handoff", "out_of_scope": "decline", "lookup": "lookup", "small_talk": "decline",
                        "hospital_info": "decline", "talk": "talk", "check_in": "talk"}.get(last_q["intent"] if last_q else None, "answer")
                if kind == "decline" and m["text"] == chat.HELP_TEXT:
                    kind = "help"                                          # D-111: the guide with tappable examples
                parsed = last_q["parsed"] if last_q else {}
                talks += kind == "talk"
                hour = int(m["sent_at"][11:13])
                out.append({"kind": kind, "m": m, "q": last_q["row"] if last_q else None, "danger": last_q["danger"] if last_q else False,
                            "reason": parsed.get("reason"), "cluster": parsed.get("cluster"), "share": parsed.get("share"),
                            "mood": parsed.get("mood"),
                            "actions": actions(user_id, last_q["row"]["text"], kind, last_q["danger"], parsed.get("reason"), parsed.get("mood")) if last_q else [],
                            # D-117 (BOT BR-007): a gentle word late at night, and after a long talk — never a reason to stay
                            "late": kind == "talk" and (hour >= late_from or hour < late_to),
                            "long": kind == "talk" and talks == companion.get("long_talk_turns", 6),
                            "case": case_of(last_q["row"]) if kind == "handoff" and last_q else None,
                            "link": lookup.link(user_id, last_q["parsed"]) if kind == "lookup" else None,
                            "danger_topic": kind == "answer" and last_q is not None and classify.danger_topic(last_q["row"]["text"]),
                            # FR-016 (D-119 proposed): the source the answer follows, or the entry shown instead of a held answer (D-226)
                            "source": (knowledge.by_id(last_q["parsed"].get("source")) or {}).get("source")
                                      if kind == "answer" and last_q and m["text"] != guard.FALLBACK_TEXT else None})
        return out

    def page(request: Request, user, conversation_id: str | None, status: int = 200, error: str | None = None, text: str = "", *,
             check_in: bool = False, week_note: dict | None = None, week: int | None = None):
        found = bubbles(conversation_id, user["user_id"]) if conversation_id else []
        for i, b in enumerate(found):          # the late-night word only once, on the last talk bubble
            b["late"] = b.get("late") and not any(x["kind"] == "talk" for x in found[i + 1:])
        return TEMPLATES.TemplateResponse(request, "chat.html", {
            "user": user, "conversation_id": conversation_id, "bubbles": found,
            "suggested": SUGGESTED, "hotline": HOTLINE, "help_guide": chat.HELP_GUIDE, "error": error, "text": text,
            "nurse_chip": NURSE_CHIP, "check_in": check_in, "week_note": week_note, "week": week,
            "check_in_question": chat.CHECK_IN_QUESTION, "check_in_choices": moods.CHOICES,
            "mood_shared": moods.shared(conn, user["user_id"]) if check_in else None,              # D-153: say who sees it
            "today_iso": clock.now().date().isoformat()}, status_code=status)

    async def handle_ask(request: Request, user_id: str, conversation_id: str | None):
        user = mother(user_id)
        text = (await request.form()).get("text") or ""
        client = llm.get_client()
        try:
            async with serial.LOCK:              # the database part only; the LLM service is awaited outside (serial.py)
                q = chat.prepare(conn, user_id, conversation_id, text, clock.now())
            if q["context"] is not None and not asked.allow(user_id):          # E-5 (D-172 proposed): only what needs the LLM
                return page(request, user, conversation_id, 429, "Many questions were sent in a short time. Wait a minute, then send this one again.", text)
            answer = await run_in_threadpool(client.answer, q["text"], q["context"]) if q["context"] is not None else None
            async with serial.LOCK:
                conversation_id = chat.save(conn, q, answer, client)
        except chat.AlreadyAsked as e:          # same question a moment ago, e.g. in another tab (D-90): show it, store nothing
            return RedirectResponse(f"/m/{user_id}/chat/{e.conversation_id}", status_code=303)
        except chat.ChatError as e:
            if e.status == 404:
                raise HTTPException(404, e.message)
            return page(request, user, conversation_id, 422, e.message, text)
        except Exception as e:   # LLM unavailable (BOT §10 Q10): nothing stored, the question is put back for "Retry"
            LOG.error("chatbot answer failed: %s", llm.describe_error(e))   # the platform log shows why; never the question or the key
            return page(request, user, conversation_id, 503, "⚠ Could not get an answer. Retry", text)
        return RedirectResponse(f"/m/{user_id}/chat/{conversation_id}", status_code=303)

    @app.get("/m/{user_id}/chat", response_class=HTMLResponse)
    def welcome(request: Request, user_id: str):
        """Offer the optional check-in only on tab entry, never in a conversation."""
        latest = conn.execute("""SELECT m.conversation_id FROM CHAT_MESSAGE m JOIN CONVERSATION c ON c.conversation_id = m.conversation_id
                                 WHERE c.user_id = ? ORDER BY m.sent_at DESC, m.rowid DESC LIMIT 1""", (user_id,)).fetchone()
        week = chat._week(conn, user_id, clock.now())
        return page(request, mother(user_id), latest[0] if latest else None,
                    check_in=chat.check_in_due(conn, user_id, clock.now()),
                    week=week, week_note=knowledge.for_week(week))                  # FR-017 (D-152 proposed): on tab entry only

    @app.post("/m/{user_id}/chat", response_class=HTMLResponse)
    async def first_question(request: Request, user_id: str):
        return await handle_ask(request, user_id, None)

    @app.post("/m/{user_id}/profile/mood-sharing")
    async def mood_sharing(request: Request, user_id: str):
        """BOT FR-018 (D-153 proposed): the mother turns sharing her mood with the care team on or off (S-103)."""
        mother(user_id)
        value = (await request.form()).get("value")
        if value not in ("0", "1"):
            raise HTTPException(422, "Unknown choice")
        try:                                     # mb360.server already holds the database lock around this request
            moods.set_shared(conn, user_id, value == "1", clock.now())
        except ValueError as e:
            raise HTTPException(409, str(e))
        return RedirectResponse(f"/m/{user_id}/profile", status_code=303)

    @app.post("/m/{user_id}/chat/check-in")
    async def check_in(request: Request, user_id: str):
        """FR-015 (D-118 proposed): one tap on the daily check-in card."""
        mother(user_id)
        form = await request.form()
        try:
            async with serial.LOCK:
                conversation_id = chat.check_in(conn, user_id, form.get("conversation_id") or None, form.get("mood") or "", clock.now())
        except chat.ChatError as e:
            if e.status == 409:
                return RedirectResponse(f"/m/{user_id}/chat", status_code=303)
            raise HTTPException(e.status, e.message)
        return RedirectResponse(f"/m/{user_id}/chat/{conversation_id}", status_code=303)

    @app.get("/m/{user_id}/chat/{conversation_id}", response_class=HTMLResponse)
    def conversation(request: Request, user_id: str, conversation_id: str):
        user = mother(user_id)
        if conn.execute("SELECT 1 FROM CONVERSATION WHERE conversation_id = ? AND user_id = ?", (conversation_id, user_id)).fetchone() is None:
            raise HTTPException(404, "Unknown conversation")
        return page(request, user, conversation_id)

    @app.post("/m/{user_id}/chat/{conversation_id}", response_class=HTMLResponse)
    async def follow_up(request: Request, user_id: str, conversation_id: str):
        return await handle_ask(request, user_id, conversation_id)

    @app.post("/m/{user_id}/chat/{conversation_id}/handoff/{message_id}")
    async def handoff(request: Request, user_id: str, conversation_id: str, message_id: str):
        mother(user_id)
        form = await request.form()
        choice = form.get("choice") or ""
        try:
            chat.handoff(conn, user_id, message_id, choice, clock.now(), form.get("share") or "chat")   # D-117: what the nurse sees
        except chat.ChatError as e:
            if e.status != 409:                  # 409: already chosen, e.g. on another device → show the choice made (FR-008/009)
                raise HTTPException(e.status, e.message)
        return RedirectResponse(f"/m/{user_id}/chat/{conversation_id}", status_code=303)
