"""A form is received completely before the request waits for the database lock (D-172, proposed; audit of 22/12/2026).

mb360.server holds serial.LOCK around a request, and a route reads its form inside it: one visitor who sent a form slowly,
or never finished it, kept every other page waiting, /readyz included. This middleware sits outside the lock. It receives
the body first — to memory, or to a temporary file above 1 MB — refuses one that is too large (413) or stops arriving
(408), and only then lets the request in."""
import asyncio
import re
import tempfile

from starlette.responses import PlainTextResponse

from .tml.diary import MAX_BYTES, MAX_PHOTOS
from .webguard import UNSAFE

MB = 1024 * 1024
FORM_MAX = 1 * MB                                  # every form without a file
DRAIN_MAX = 200 * MB                               # a refused form is still read, not kept, up to here: a browser shows the
                                                   # answer only after it has sent everything
DIARY_MAX = MAX_PHOTOS * MAX_BYTES + FORM_MAX      # the diary's own photo limits, plus its text
AUDIO_MAX = 25 * MB                                # one recording: the limit of the speech service's free plan (D-219)
_DIARY = re.compile(r"^/m/[^/]+/diary$")
_CALLS = re.compile(r"^/staff/[^/]+/calls$")
IDLE_S, TOTAL_S = 20.0, 300.0                      # technical limits: no byte for this long / the whole body
TOO_LARGE = "Dữ liệu gửi lên quá lớn. Mẹ quay lại, chọn ít ảnh hơn hoặc ảnh nhỏ hơn rồi gửi lại nhé."
TOO_LONG_CALL = "Tệp ghi âm lớn hơn 25 MB. Hãy quay lại, chọn tệp nhỏ hơn hoặc dán lời thoại."
TOO_SLOW = "Kết nối quá chậm nên biểu mẫu chưa gửi được. Mẹ quay lại và gửi lại nhé."


def limit_of(path: str) -> int:
    return DIARY_MAX if _DIARY.match(path) else AUDIO_MAX + FORM_MAX if _CALLS.match(path) else FORM_MAX


class BodyFirst:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in UNSAFE:
            return await self.app(scope, receive, send)

        async def refuse(status: int, text: str):
            await PlainTextResponse(text, status, headers={"Connection": "close"})(scope, receive, send)

        limit = limit_of(scope["path"])
        too_large = TOO_LONG_CALL if _CALLS.match(scope["path"]) else TOO_LARGE
        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > DRAIN_MAX:
            return await refuse(413, too_large)
        size, clock = 0, asyncio.get_running_loop().time
        deadline = clock() + TOTAL_S
        with tempfile.SpooledTemporaryFile(max_size=MB) as body:
            more = True
            while more:
                try:
                    message = await asyncio.wait_for(receive(), max(0.0, min(IDLE_S, deadline - clock())))
                except TimeoutError:
                    return await refuse(408, TOO_SLOW)
                if message["type"] == "http.disconnect":
                    return                         # she left before the form was complete: nothing to do
                chunk, more = message.get("body", b""), message.get("more_body", False)
                size += len(chunk)
                if size > DRAIN_MAX:
                    break
                if size <= limit:
                    body.write(chunk)
            if size > limit:
                return await refuse(413, too_large)
            body.seek(0)
            sent = False

            async def replay():
                nonlocal sent
                if sent:
                    return await receive()         # what comes after the body: the disconnect
                chunk = body.read(MB)
                sent = body.tell() >= size
                return {"type": "http.request", "body": chunk, "more_body": not sent}

            await self.app(scope, replay, send)
