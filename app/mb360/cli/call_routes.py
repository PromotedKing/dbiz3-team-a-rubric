"""CLI FR-049 (D-219, proposed): the note of a phone call, S-108.

As the chatbot (bot.routes.handle_ask), these routes hold serial.LOCK only around the database: the AI service may need half
a minute, and the other users must not wait for it (serial.locks_itself lists them)."""
import logging
import sqlite3

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from .. import audit, bodyfirst, clock, serial, ui
from ..bot import llm, pace
from . import ai_text, call_notes, notices

LOG = logging.getLogger("mb360.cli")
NOT_ALLOWED = "This mother has not allowed AI summaries of her calls. Write the note yourself."
BUSY = "Many requests were sent to the AI in a short time. Wait a minute, then try again."


def register(app: FastAPI, conn: sqlite3.Connection, page, staff, nurse_on_shift) -> None:
    asked = pace.Pace()

    def nurse(staff_id: str) -> dict:
        me = staff(staff_id)
        if me["role"] != "Nurse":
            raise HTTPException(403, "Only a nurse can do this")
        return me

    def calls_page(request: Request, me: dict, mother: str = "", transcript: str = "", error: str = "", status: int = 200):
        return page(request, "staff_calls.html", me=me, mother=mother, transcript=transcript, error=error,
                    mothers=[dict(m) | {"allowed": call_notes.allowed(conn, m["user_id"])} for m in conn.execute(
                        "SELECT user_id, full_name, record_code FROM USER_ACCOUNT WHERE role = 'Mother' ORDER BY full_name").fetchall()],
                    calls=call_notes.of_nurse(conn, me["staff_id"]), ai=ai_text.helper("complete") is not None,
                    listens=ai_text.helper("transcribe") is not None, badge=notices.count(conn, me["staff_id"], me["role"]), nav="calls", status_code=status)

    def own_call(me: dict, call_id: str) -> dict:
        call = call_notes.find(conn, call_id)
        if call is None:
            raise HTTPException(404, "Unknown call")
        if call["nurse_id"] != me["staff_id"] and not call["checked_at"]:
            raise HTTPException(403, "Only the nurse who took this call can open its draft")
        return call

    def call_page(request: Request, me: dict, call: dict, error: str = "", status: int = 200):
        return page(request, "staff_call.html", me=me, call=call, sections=call_notes.SECTIONS, danger=call_notes.danger(call["transcript"]),
                    allowed=call_notes.allowed(conn, call["user_id"]), ai=ai_text.helper("complete") is not None, too_long=len(call["transcript"]) > call_notes.AI_MAX, error=error,
                    badge=notices.count(conn, me["staff_id"], me["role"]), nav="calls", status_code=status)

    async def draft(call_id: str) -> None:
        """Outside the lock: the AI writes, from the masked words only. A failure leaves the call without a draft; its words are kept."""
        async with serial.LOCK:
            call = call_notes.find(conn, call_id)
            if call is None or not call["transcript"] or not call_notes.allowed(conn, call["user_id"]) \
                    or ai_text.helper("complete") is None or len(call["transcript"]) > call_notes.AI_MAX:
                return
            words = ai_text.mask(conn, call["user_id"], call["transcript"])
        try:
            written = call_notes.check(await run_in_threadpool(ai_text.helper("complete").complete, call_notes.PROMPT, words), words)
        except Exception as e:
            LOG.error("call summary failed: %s", llm.describe_error(e))      # never the words, the answer or the key
            return
        async with serial.LOCK:
            call_notes.keep_draft(conn, call_id, written)

    @app.get("/staff/{staff_id}/calls", response_class=HTMLResponse)
    def calls(request: Request, staff_id: str, mother: str = "", sample: int = 0):
        return calls_page(request, nurse(staff_id), mother, call_notes.SAMPLE if sample and ui.SHOWCASE else "")

    @app.post("/staff/{staff_id}/calls", response_class=HTMLResponse)
    async def new_call(request: Request, staff_id: str):
        form = await request.form()
        mother, transcript, file = form.get("mother") or "", (form.get("transcript") or "").strip(), form.get("audio")
        data = await file.read() if hasattr(file, "read") else b""
        listener, kind, error, status = ai_text.helper("transcribe"), call_notes.kind_of(data), "", 422
        async with serial.LOCK:
            me = nurse_on_shift(staff_id)
            if conn.execute("SELECT 1 FROM USER_ACCOUNT WHERE user_id = ? AND role = 'Mother'", (mother,)).fetchone() is None:
                error = "Choose the mother"
            elif form.get("self") == "1":                                         # without AI: nothing of the call is sent or kept
                call_id = call_notes.add(conn, mother, staff_id, call_notes.WRITTEN, "", clock.now())
                return RedirectResponse(f"/staff/{staff_id}/calls/{call_id}", status_code=303)
            elif not call_notes.allowed(conn, mother):
                error = NOT_ALLOWED
            elif form.get("informed") != "1":
                error = "Tell the mother first, then tick the box"
            elif not data and not transcript:
                error = "Choose a recording or paste the words of the call"
            elif data and listener is None:
                error = "The AI is not switched on here: paste the words of the call and write the note yourself."
            elif data and kind is None:
                error = "This file is not a recording the app can read (mp3, m4a, wav, ogg, webm, flac)"
            elif len(data) > bodyfirst.AUDIO_MAX or len(transcript) > call_notes.TEXT_MAX:
                error = "This call is too long for one note"
            elif ai_text.helper("complete") and not asked.allow(staff_id):
                error, status = BUSY, 429
            if error:
                return calls_page(request, me, mother, transcript, error, status)
        if data:
            try:
                transcript = await run_in_threadpool(listener.transcribe, data, kind)
            except Exception as e:
                LOG.error("transcription failed: %s", llm.describe_error(e))
                transcript = ""
        async with serial.LOCK:
            if not transcript:
                return calls_page(request, me, mother, "", "The app could not get the words of this recording. Try again, or paste the words of the call.", 503)
            if conn.execute("SELECT 1 FROM USER_ACCOUNT WHERE user_id = ?", (mother,)).fetchone() is None:      # the demo was started again meanwhile
                raise HTTPException(404, "Unknown mother")
            if not call_notes.allowed(conn, mother):                              # she turned it off meanwhile
                return calls_page(request, me, mother, "", NOT_ALLOWED, 422)
            call_id = call_notes.add(conn, mother, staff_id, call_notes.RECORDING if data else call_notes.PASTED, transcript, clock.now())
        await draft(call_id)
        return RedirectResponse(f"/staff/{staff_id}/calls/{call_id}", status_code=303)

    @app.get("/staff/{staff_id}/calls/{call_id}", response_class=HTMLResponse)
    def one_call(request: Request, staff_id: str, call_id: str):
        me = nurse(staff_id)
        return call_page(request, me, own_call(me, call_id))

    @app.post("/staff/{staff_id}/calls/{call_id}", response_class=HTMLResponse)
    async def change_call(request: Request, staff_id: str, call_id: str):
        form = await request.form()
        action, here = form.get("action"), f"/staff/{staff_id}/calls/{call_id}"
        async with serial.LOCK:
            me = nurse_on_shift(staff_id)
            call = own_call(me, call_id)
            if call["checked_at"]:
                raise HTTPException(409, "This note is saved and can no longer be changed")
            if action == "save":
                note = call_notes.lines(form)
                if not note:
                    return call_page(request, me, call, "Write at least one line before saving", 422)
                call_notes.save(conn, call_id, note, clock.now())
                audit.reviewed(conn, staff_id, call["user_id"], clock.now(), "call_note")
                return RedirectResponse(here, status_code=303)
            if action == "discard":
                call_notes.discard(conn, call_id)
                return RedirectResponse(f"/staff/{staff_id}/calls", status_code=303)
            if action != "retry":
                raise HTTPException(422, "Unknown choice")
            if not asked.allow(staff_id):
                return call_page(request, me, call, BUSY, 429)
        await draft(call_id)
        return RedirectResponse(here, status_code=303)
