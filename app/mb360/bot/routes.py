"""BOT routes — specs/008-bot-chat/contracts/http-routes.md (S-031, S-032 – S-034)."""
import json
import logging
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from .. import clock, serial, ui
from ..acc import notices
from . import chat, classify, guard, knowledge, llm, lookup

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))
ui.install(TEMPLATES)
SUGGESTED = ("What can the chatbot do?",                                               # D-111 (proposed): opens the help guide
             "Trouble sleeping during pregnancy", "Should I exercise?", "Leg cramps")   # Màn 11
LOG = logging.getLogger("mb360.bot")
HOTLINE = chat.HOTLINE   # placeholder (BOT §10 Q8)


def register(app: FastAPI, conn: sqlite3.Connection) -> None:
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
        out, last_q = [], None
        for m in rows:
            if m["sender"] == "Mother":
                parsed = json.loads(m["parsed_intent"]) if m["parsed_intent"] else {}
                last_q = {"row": m, "intent": parsed.get("intent"), "parsed": parsed,
                          "danger": chat.danger_of(m)}                     # stored when classified (D-101)
                out.append({"kind": "question", "m": m})
            else:
                kind = {"needs_nurse": "handoff", "out_of_scope": "decline", "lookup": "lookup", "small_talk": "decline",
                        "hospital_info": "decline"}.get(last_q["intent"] if last_q else None, "answer")
                if kind == "decline" and m["text"] == chat.HELP_TEXT:
                    kind = "help"                                          # D-111: the guide with tappable examples
                out.append({"kind": kind, "m": m, "q": last_q["row"] if last_q else None, "danger": last_q["danger"] if last_q else False,
                            "case": case_of(last_q["row"]) if kind == "handoff" and last_q else None,
                            "link": lookup.link(user_id, last_q["parsed"]) if kind == "lookup" else None,
                            "danger_topic": kind == "answer" and last_q is not None and classify.danger_topic(last_q["row"]["text"]),
                            # FR-016 (D-119 proposed): the source the answer follows; none for an answer held by the output check
                            "source": (knowledge.by_id(last_q["parsed"].get("source")) or {}).get("source")
                                      if kind == "answer" and last_q and m["text"] != guard.FALLBACK_TEXT else None})
        return out

    def page(request: Request, user, conversation_id: str | None, status: int = 200, error: str | None = None, text: str = ""):
        return TEMPLATES.TemplateResponse(request, "chat.html", {
            "user": user, "conversation_id": conversation_id, "bubbles": bubbles(conversation_id, user["user_id"]) if conversation_id else [],
            "suggested": SUGGESTED, "hotline": HOTLINE, "help_guide": chat.HELP_GUIDE, "error": error, "text": text}, status_code=status)

    async def handle_ask(request: Request, user_id: str, conversation_id: str | None):
        user = mother(user_id)
        text = (await request.form()).get("text") or ""
        client = llm.get_client()
        try:
            async with serial.LOCK:              # the database part only; the LLM service is awaited outside (serial.py)
                q = chat.prepare(conn, user_id, conversation_id, text, clock.now())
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
        """The tab reopens the mother's latest conversation (Màn 11); the welcome only when she has none."""
        latest = conn.execute("""SELECT m.conversation_id FROM CHAT_MESSAGE m JOIN CONVERSATION c ON c.conversation_id = m.conversation_id
                                 WHERE c.user_id = ? ORDER BY m.sent_at DESC, m.rowid DESC LIMIT 1""", (user_id,)).fetchone()
        return page(request, mother(user_id), latest[0] if latest else None)

    @app.post("/m/{user_id}/chat", response_class=HTMLResponse)
    async def first_question(request: Request, user_id: str):
        return await handle_ask(request, user_id, None)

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
        choice = (await request.form()).get("choice") or ""
        try:
            chat.handoff(conn, user_id, message_id, choice, clock.now())
        except chat.ChatError as e:
            if e.status != 409:                  # 409: already chosen, e.g. on another device → show the choice made (FR-008/009)
                raise HTTPException(e.status, e.message)
        return RedirectResponse(f"/m/{user_id}/chat/{conversation_id}", status_code=303)
