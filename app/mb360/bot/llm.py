"""LLM clients for the chatbot (research R1; D-76, D-83, D-84).

get_client() picks, in this order: FakeLLM when MB360_LLM=fake; GroqLLM (Groq's free plan, D-84) when GROQ_API_KEY is
set; GeminiLLM (Google AI Studio, D-83) when GEMINI_API_KEY is set; otherwise the fallback — FakeLLM for the tests and
mb360.main, LocalAnswers (a few written answers, no network) for mb360.server. Keys are read from the environment or the
local, git-ignored `.env`, never from the repository. Only the question, the earlier general turns of the conversation and
the gestational week are ever passed in (BR-001; BOT §5.3 E-3) — and, since D-119 (proposed), the matching entry of the
app's public knowledge base (knowledge.json, FR-016), so that the answer follows a named source.
`complete` and `transcribe` serve the note of a phone call, not the chatbot (D-219, proposed): the words are masked by
cli.ai_text first."""
import json
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"
SUMMARY_TOKENS, SUMMARY_TIMEOUT = 2500, 60.0        # a summary is longer than a chat answer, and nobody else waits for it
# What the speech service is told to expect (its limit: 224 tokens): a hint for the spelling, nothing about the mother. No reading
# in it and nothing that says all is well: on a silent part the service may write the hint itself (tried 27/12/2026)
AUDIO_HINT = ("Y tá Bệnh viện Thu Cúc gọi cho sản phụ. Chị có triệu chứng gì không, có khó thở, nhìn mờ, đau bụng hay ra máu không ạ? "
              "Dạ, em hơi chóng mặt. Em tự đo huyết áp ở nhà bằng máy, đơn vị mmHg.")
UNSURE = "[?]"                 # before a line the speech service was not sure of
SYSTEM_PROMPT = (
    "You are the first-line assistant of the Mother & Baby 360 app of Thu Cuc Hospital. Answer only general questions "
    "about pregnancy, prenatal care, nutrition and postpartum wellness, briefly and in the language of the question. "
    "Politely decline any other topic. Never diagnose, never interpret the mother's own symptoms or results, never "
    "give a personal treatment or a medicine dose; say that a nurse or doctor should be consulted instead. "
    "When suggesting foods, suggest only foods widely accepted as safe in pregnancy; never suggest or even name as an option "
    "a food whose safety in pregnancy is debated or that pregnant women are usually told to limit (for example liver and "
    "other organ meats, rau ngót, unripe papaya, pineapple), and if the mother asks about such a food, say that she should "
    "ask her doctor. "   # 15/11/2026 after a live Groq answer suggested liver; examples widened 26/11/2026 (iron answers held by guard.py); Pending SME
    "When the question names a warning sign of pregnancy (bleeding, fluid leaking, severe pain, fits, dizziness, the baby "
    "not moving), explain it in general terms and end by telling the mother to go to the hospital or call the emergency "
    "number at once if it is happening to her now. "   # D-92 (proposed): general questions about a danger sign reach the LLM
    "When the message gives a reference from the hospital's knowledge base, base the answer on it, do not contradict it "
    "and do not add numbers it does not give; if the question goes beyond it, give only widely accepted general advice and "
    "say she can ask her doctor. "   # D-119 (proposed): FR-016
    "Address the user as 'mẹ'. Keep every answer under 70 words (at most 450 characters), in plain sentences without markdown."
)
# FR-013, BOT BR-007 (D-117 proposed): the companion — added to SYSTEM_PROMPT when the mother shares a feeling or her
# everyday life. Team draft, Pending SME. The same limits apply: no diagnosis, no medical record (BR-001), the output check.
TALK_PROMPT = SYSTEM_PROMPT + (
    " Now the mother is sharing how she feels or her everyday life in pregnancy. Reply as a warm, calm friend from the "
    "hospital's app, calling yourself 'mình': first acknowledge her feeling in one sentence without judging, then at most two "
    "gentle, practical ideas (rest, a short walk, talking with her husband, family or friends, writing in the app's diary), "
    "then one short open question so she can go on. You are an AI assistant: never pretend to be a person, never express "
    "love or romantic feelings, never ask her to stay or make her feel guilty for leaving, and encourage her to share with "
    "the people around her and her care team. Do not take sides in a family conflict, do not discuss politics or religion, "
    "do not confirm or reject traditional pregnancy taboos (say she can ask her doctor), never guess the baby's sex, and "
    "never name a mental illness. If she mentions a symptom, hopelessness, harming herself or the baby, or violence, tell "
    "her to tap Connect to nurse or call the hotline now."
)


def prompt_for(context: dict | None) -> str:
    return TALK_PROMPT if (context or {}).get("mode") == "talk" else SYSTEM_PROMPT


def with_reference(text: str, context: dict | None) -> str:
    """D-119 (proposed): the question followed by the matching knowledge-base entry and its source (FR-016)."""
    ref = (context or {}).get("reference")
    if not ref:
        return text
    return f"{text}\n\n(Tài liệu tham khảo của bệnh viện, nguồn {ref['source']['org']} – {ref['source']['title']}: {ref['text']})"


class FakeLLM:
    name = "fake"

    def __init__(self):
        self.last_input = None

    def answer(self, question: str, context: dict) -> str:
        self.last_input = (question, context)
        return "[Sample chatbot answer]"


class LocalAnswers:
    """The v1.0.0 app's answers when no Groq or Gemini key is set: short general advice in Vietnamese, chosen by topic. Sample text, Pending SME (D-81)."""
    name = "local"
    CLOSING = " Mẹ hỏi thêm bác sĩ ở lần khám tới nếu cần nhé."
    TOPICS = (
        (("mất ngủ", "khó ngủ", "ngủ"), "Mẹ thử nằm nghiêng, kê gối giữa hai chân và sau lưng, đi ngủ đúng giờ và hạn chế uống nhiều nước ngay trước khi ngủ. Một chút vận động nhẹ ban ngày cũng giúp dễ ngủ hơn."),
        (("tập thể dục", "vận động", "yoga", "đi bộ"), "Nếu bác sĩ không dặn gì khác, mẹ có thể đi bộ nhẹ, tập yoga bầu hoặc bơi, khoảng 30 phút mỗi ngày. Mẹ tránh động tác dễ ngã hoặc nằm ngửa lâu, và dừng lại khi thấy mệt."),
        (("chuột rút",), "Khi bị chuột rút, mẹ duỗi thẳng chân, kéo mũi bàn chân về phía người và xoa bóp nhẹ. Ban ngày mẹ nhớ uống đủ nước, vận động nhẹ và ăn thực phẩm giàu canxi."),
        (("ốm nghén", "nghén"), "Mẹ thử chia nhỏ bữa ăn, ăn chút bánh khô ngay khi thức dậy và tránh mùi gây khó chịu. Gừng và uống từng ngụm nước nhỏ cũng có thể giúp dễ chịu hơn."),
        (("sữa", "cho con bú"), "Cho bé bú sớm và thường xuyên là cách tốt nhất để có nhiều sữa. Mẹ nhớ uống đủ nước, ăn đủ bữa và nghỉ ngơi khi có thể."),
        (("rạn da", "kem rạn", "vết rạn", "stretch mark"), "Rạn da khi mang thai rất thường gặp. Mẹ giữ ẩm da hằng ngày, uống đủ nước và tăng cân từ từ theo lời bác sĩ. Trước khi mua kem trị rạn, mẹ hỏi bác sĩ xem thành phần có an toàn khi mang thai không."),
        (("ăn", "dinh dưỡng", "thực phẩm", "uống"), "Mẹ nên ăn đa dạng: đạm từ thịt nạc, trứng, cá ít thuỷ ngân; sắt và canxi từ rau xanh đậm, sữa; thêm trái cây và ngũ cốc nguyên hạt. Mẹ tránh đồ sống, tái và rượu bia."),
    )
    # D-117 (proposed): talk replies without a key — sample text, Pending SME
    TALK = (
        (("cãi nhau", "giận", "cáu", "mẹ chồng", "nhà chồng", "chồng không hiểu"),
         "Mình hiểu, những lúc trong nhà không êm thật dễ làm mẹ mệt lòng. Mang thai khiến cảm xúc dễ lên xuống hơn, mẹ không có lỗi đâu. Khi bình tĩnh lại, mẹ thử nói với người thân điều mẹ cần nhất lúc này nhé. Chuyện gì làm mẹ buồn nhất vậy?"),
        (("sợ đẻ", "sợ sinh", "lo sinh", "sợ đau đẻ"),
         "Lo lắng trước ngày sinh là điều rất nhiều mẹ trải qua. Mẹ có thể ghi lại những điều băn khoăn để hỏi bác sĩ ở lần khám tới, và tìm hiểu lớp tiền sản của bệnh viện. Mẹ lo nhất điều gì khi nghĩ về ngày sinh?"),
        (("béo", "xấu", "rạn da"),
         "Cơ thể mẹ đang làm một việc thật kỳ diệu là nuôi em bé, nên thay đổi là điều bình thường. Mẹ cứ đối xử dịu dàng với bản thân nhé. Hôm nay mẹ đã làm điều gì nhỏ để chăm sóc mình chưa?"),
        (("mệt", "uể oải", "áp lực", "đi làm"),
         "Mẹ vất vả quá. Mang thai làm cơ thể mệt hơn bình thường, mẹ cho phép mình nghỉ ngơi nhiều hơn một chút nhé, và nhờ người thân đỡ đần khi có thể. Điều gì đang làm mẹ thấy nặng nề nhất?"),
        (("hạnh phúc", "vui", "háo hức", "hào hứng", "mong"),
         "Nghe mẹ kể mà mình cũng vui lây! Những khoảnh khắc như vậy thật đáng nhớ, mẹ có thể ghi lại trong nhật ký của app để sau này đọc lại. Hôm nay có điều gì làm mẹ vui nhất?"),
        (("buồn", "lo", "sợ", "cô đơn", "tủi thân", "khóc", "căng thẳng", "stress", "bất an", "hồi hộp", "nhớ nhà"),
         "Mình nghe mẹ đây. Mang thai có nhiều cảm xúc lên xuống, buồn hay lo đều dễ hiểu và mẹ không phải mang một mình. Mẹ thử chia sẻ với chồng hoặc người thân, và nghỉ ngơi một chút nhé. Điều gì làm mẹ bận lòng nhất lúc này?"),
    )
    TALK_DEFAULT = "Mình ở đây nghe mẹ kể. Mẹ cứ chia sẻ điều mẹ đang nghĩ nhé, mình sẽ lắng nghe. Hôm nay của mẹ thế nào?"
    GENERAL = "Đây là câu hỏi chung về thai kỳ. Mẹ nên giữ lịch khám đều, ăn uống đủ chất, nghỉ ngơi hợp lý và ghi lại những gì muốn hỏi để trao đổi với bác sĩ."

    def answer(self, question: str, context: dict) -> str:
        from . import knowledge
        from .classify import has_any
        if (context or {}).get("mode") == "talk":                                  # D-117: the companion
            return next((answer for words, answer in self.TALK if has_any(question, list(words))), self.TALK_DEFAULT)
        entry = (context or {}).get("reference") or knowledge.find(question)   # D-119: the sourced entry first
        if entry:
            return entry["text"] if "bác sĩ" in entry["text"] else entry["text"] + self.CLOSING
        body = next((answer for words, answer in self.TOPICS if has_any(question, list(words))), self.GENERAL)
        return body + self.CLOSING


class GeminiLLM:
    """Google AI Studio (Gemini API, free tier possible; D-76, D-83). Only general questions reach it (BR-002) and only the
    question, the earlier general turns and the gestational week are sent (BR-001). The Interactions API is tried first; if
    the Interactions API answers 404, the older generateContent is used. Any failure raises, so the chat shows "Retry" (BOT §10 Q10)."""
    name = "gemini"
    BASE = "https://generativelanguage.googleapis.com/v1beta"
    MAX_TOKENS = 600
    _prompt = SYSTEM_PROMPT        # set per call by answer() (D-117: the companion prompt for talk)

    def __init__(self, api_key: str, model: str, timeout: float = 15.0):
        self.api_key, self.model, self.timeout = api_key, model, timeout

    def _post(self, url: str, body: dict, extra: dict | None = None) -> dict:
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key, **(extra or {})})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    @staticmethod
    def _turns(question: str, context: dict) -> list[tuple[str, str]]:
        turns = []
        for t in context.get("earlier", []):
            turns += [("user", t["question"]), ("model", t["answer"])]
        week = context.get("gestational_week")
        return turns + [("user", with_reference(f"(Tuần thai {week}) {question}" if week is not None else question, context))]

    def _interaction(self, turns) -> str:
        """Interactions API, the one Google documents for new projects (reference checked 07/11/2026); stateless (store: false)."""
        *earlier, (_, question) = turns
        transcript = "".join(f"{'Mẹ hỏi' if role == 'user' else 'Trợ lý trả lời'}: {text}\n" for role, text in earlier)
        data = self._post(f"{self.BASE}/interactions", {
            "model": self.model, "system_instruction": self._prompt, "store": False,
            "input": (f"Các lượt trước trong cuộc trò chuyện:\n{transcript}\nCâu hỏi mới: {question}" if transcript else question),
            "generation_config": {"max_output_tokens": self.MAX_TOKENS}})
        if data.get("output_text"):
            return data["output_text"]
        texts = []
        for step in data.get("steps") or []:
            if step.get("type") == "model_output":
                content = step.get("content")
                texts = [content] if isinstance(content, str) else [c.get("text", "") for c in content or [] if c.get("type") == "text"]
        return "".join(texts)

    def _generate_content(self, turns) -> str:
        """The older generateContent endpoint, still supported for existing integrations."""
        data = self._post(f"{self.BASE}/models/{self.model}:generateContent", {
            "systemInstruction": {"parts": [{"text": self._prompt}]},
            "contents": [{"role": role, "parts": [{"text": text}]} for role, text in turns],
            "generationConfig": {"maxOutputTokens": self.MAX_TOKENS}})
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))

    def complete(self, system: str, text: str) -> str:
        """D-219 (proposed): one JSON object about one text, for the note of a phone call (cli.call_notes)."""
        data = GeminiLLM(self.api_key, self.model, SUMMARY_TIMEOUT)._post(f"{self.BASE}/models/{self.model}:generateContent", {
            "systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": text}]}],
            "generationConfig": {"maxOutputTokens": SUMMARY_TOKENS, "responseMimeType": "application/json"}})
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"] if not p.get("thought"))

    def answer(self, question: str, context: dict) -> str:
        self._prompt = prompt_for(context)
        turns = self._turns(question, context)
        try:
            text = self._interaction(turns)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            text = self._generate_content(turns)
        if not text.strip():
            raise ValueError("empty answer from Gemini")
        return text.strip()


def describe_error(e: Exception) -> str:
    """One log line: the HTTP status and Google's own error message, without the request (no key, no question)."""
    if isinstance(e, urllib.error.HTTPError):
        try:
            detail = json.loads(e.read().decode("utf-8", "replace")).get("error", {})
            return f"HTTP {e.code} {detail.get('status') or detail.get('code') or ''}: {str(detail.get('message', ''))[:300]} [{e.url.split('?')[0]}]"
        except Exception:
            return f"HTTP {e.code} [{e.url.split('?')[0]}]"
    return f"{type(e).__name__}: {str(e)[:300]}"


class GroqLLM:
    """Groq's free plan (D-84): OpenAI-style chat completions, no card needed. Same rules as GeminiLLM: only general
    questions, only the question, the earlier general turns and the gestational week (BR-001, BR-002); any failure raises."""
    name = "groq"
    URL = "https://api.groq.com/openai/v1/chat/completions"
    AUDIO_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
    AUDIO_MODEL = "whisper-large-v3"        # on the free plan, files up to 25 MB (checked 27/12/2026)
    MAX_TOKENS = 1024        # reasoning models count their thinking here too

    def __init__(self, api_key: str, model: str, timeout: float = 15.0):
        self.api_key, self.model, self.timeout = api_key, model, timeout

    def answer(self, question: str, context: dict) -> str:
        messages = [{"role": "system", "content": prompt_for(context)}]
        for t in context.get("earlier", []):
            messages += [{"role": "user", "content": t["question"]}, {"role": "assistant", "content": t["answer"]}]
        week = context.get("gestational_week")
        messages.append({"role": "user", "content": with_reference(f"(Tuần thai {week}) {question}" if week is not None else question, context)})
        body = {"model": self.model, "messages": messages, "max_completion_tokens": self.MAX_TOKENS}
        return self._chat(body, self.timeout)

    def _post(self, url: str, data: bytes, content_type: str, timeout: float) -> dict:
        req = urllib.request.Request(url, data=data, method="POST", headers={
            "Content-Type": content_type, "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "mb360-chatbot/1.0"})       # Groq's edge refuses the default Python agent
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _chat(self, body: dict, timeout: float) -> str:
        data = self._post(self.URL, json.dumps(body).encode("utf-8"), "application/json", timeout)
        text = (data["choices"][0]["message"].get("content") or "").strip()
        if not text:
            raise ValueError("empty answer from Groq")
        return text

    def complete(self, system: str, text: str) -> str:
        """D-219 (proposed): one JSON object about one text, for the note of a phone call (cli.call_notes)."""
        return self._chat({"model": self.model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}],
                           "max_completion_tokens": SUMMARY_TOKENS, "response_format": {"type": "json_object"}}, SUMMARY_TIMEOUT)

    def transcribe(self, data: bytes, kind: str) -> str:
        """D-219 (proposed): the words of a recording, one line for each part it heard; "[?]" before a part it was not sure of
        (Groq: avg_logprob of -0.5 or lower; Whisper's own limits for silence and for repeated words). The file goes out as "call.<kind>": its own name may hold a name."""
        mark = uuid.uuid4().hex
        fields = "".join(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'
                         for k, v in (("model", self.AUDIO_MODEL), ("language", "vi"), ("prompt", AUDIO_HINT), ("response_format", "verbose_json")))
        head = f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="call.{kind}"\r\nContent-Type: application/octet-stream\r\n\r\n'
        body = (fields + head).encode() + data + f"\r\n--{mark}--\r\n".encode()
        answer = self._post(self.AUDIO_URL, body, f"multipart/form-data; boundary={mark}", SUMMARY_TIMEOUT)
        lines = []
        for part in answer.get("segments") or []:
            unsure = part.get("avg_logprob", 0) <= -0.5 or part.get("no_speech_prob", 0) > 0.6 or part.get("compression_ratio", 0) > 2.4
            words = (part.get("text") or "").strip()
            unsure = unsure or "subscribe" in words.lower() or "cho kênh" in words.lower()      # Whisper's own words for a silent part
            if lines and words and lines[-1].removeprefix(UNSURE).strip() == words:         # it repeats itself when it hears nothing new
                lines[-1] = f"{UNSURE} {words}"
            elif words:
                lines.append(f"{UNSURE} {words}" if unsure else words)
        return "\n".join(lines) or (answer.get("text") or "").strip()


DEFAULT_MODEL = "gemini-3.5-flash-lite"          # Google's suggestion for new projects, free tier (checked 07/11/2026)
GROQ_DEFAULT_MODEL = "openai/gpt-oss-120b"     # on Groq's free plan (checked 07/11/2026)


def describe() -> str:
    """For the panel beside the phone: which chatbot answers."""
    client = get_client()
    if isinstance(client, GroqLLM):
        return f"Groq · {client.model}"
    return f"Gemini · {client.model}" if isinstance(client, GeminiLLM) else client.name


_fallback = FakeLLM


def use_fallback(client_class) -> None:
    """The client used when no Groq or Gemini key is set (mb360.server: LocalAnswers; tests: FakeLLM)."""
    global _fallback
    _fallback = client_class


def _env_file_values() -> dict:
    values = {}
    try:
        for line in Path(ENV_FILE).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return values


def get_client():
    if os.environ.get("MB360_LLM") == "fake":
        return FakeLLM()
    file_values = _env_file_values()
    def setting(name):
        return os.environ.get(name) or file_values.get(name)

    if setting("GROQ_API_KEY"):          # D-84: Groq first, it is free
        return GroqLLM(setting("GROQ_API_KEY"), setting("GROQ_MODEL") or GROQ_DEFAULT_MODEL)
    if setting("GEMINI_API_KEY"):
        return GeminiLLM(setting("GEMINI_API_KEY"), setting("GEMINI_MODEL") or DEFAULT_MODEL)
    return _fallback()


if __name__ == "__main__":          # uv run python app/mb360/bot/llm.py  → one test question, to check the key
    client = get_client()
    print("client:", describe())
    try:
        print(client.answer("Tuần 24 mẹ nên ăn thêm gì?", {"gestational_week": 24, "earlier": []}))
    except urllib.error.HTTPError as e:
        print("Refused:", e.code, e.read().decode("utf-8", "replace")[:300])
