"""BOT FR-006, FR-010, FR-011, BR-002, BR-005: classify a question (research R2).

Order: danger phrase or danger cluster (D-117) → needs_nurse (+ danger); personal-health marker or symptom / medicine word,
distress, violence or ending the pregnancy → needs_nurse; her own measured value → needs_nurse (D-178 proposed); a data lookup (FR-012, D-89 proposed) → lookup, or needs_nurse when
it also asks what the value means (BR-002, BR-006); the baby's sex → a fixed reply; sharing feelings or everyday life in
pregnancy → talk (FR-013, D-117 proposed); no pregnancy-topic word → out_of_scope; otherwise general. A symptom is checked before the topic so that a question about
the mother's own health is offered to a nurse instead of being declined (BR-002).

Words match whole words only ("ăn" does not match "khăn", "eat" does not match "weather"); an English entry may take
-s / -es / -ed / -ing, and an entry ending in "*" matches any ending. A question typed without Vietnamese accents is
compared without accents ("ra mau" matches "ra máu"); a question with accents keeps them, so "an toàn" never reads as
"ăn". The word lists are provisional (keywords.json, Pending SME — BOT Q2, Q12, Q14) and are read on each call."""
import json
import re
import unicodedata
from functools import cache
from pathlib import Path

KEYWORDS_FILE = Path(__file__).with_name("keywords.json")


def _lists() -> dict:
    return json.loads(Path(KEYWORDS_FILE).read_text(encoding="utf-8"))


def plain(text: str) -> str:
    """Lower case, without Vietnamese accents (đ → d)."""
    text = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    return unicodedata.normalize("NFC", "".join(c for c in text if unicodedata.category(c) != "Mn"))


def _pattern(phrase: str) -> str:
    stem = phrase.rstrip("*")
    words = r"\s+".join(re.escape(w) for w in stem.split())
    tail = r"\w*" if phrase.endswith("*") else r"(?:s|es|ed|ing)?(?!\w)"
    return r"(?<!\w)" + words + tail


@cache
def _rx(phrase: str) -> re.Pattern:
    return re.compile(_pattern(phrase))     # the lists hold more phrases than the re module's own cache


def has_any(text: str, phrases: list[str]) -> bool:
    """True when the question contains one of the phrases as whole words (accent rule above)."""
    lowered = (text or "").lower()
    accentless = lowered == plain(lowered)
    for p in phrases:
        p = p.lower()
        if accentless:
            if _rx(plain(p)).search(lowered):
                return True
        elif _rx(p).search(lowered):
            return True
    return False


def without(text: str, phrases: list[str]) -> str:
    """The text with these phrases taken out (accent rule above)."""
    accentless = text.lower() == plain(text)
    for p in phrases:
        text = _rx(plain(p) if accentless else p).sub(" ", text.lower())
    return text


_CLAUSE = re.compile(r"[,.;:!?\n]|\b(?:nhưng|nhung|mà|but|however)\b")
_WORD = re.compile(r"[\w']+")


def danger_hits(text: str, phrases: list[str], negation: dict | None) -> tuple[bool, bool]:
    """(an affirmed danger phrase, a denied one) — BOT §10 Q15, D-91 (proposed).

    A danger phrase is denied only when, in the same clause, a negator ("không", "chưa", "not", "no" …) comes right
    before it, with at most four filler words between ("không bị", "không hề có", "don't have any"). Anything else
    stays a danger sign, the safe side: "không biết có bị ra máu không", "không còn ra máu" (it bled before) and
    "không ra máu nhưng đau bụng dữ dội" (the second sign is not denied). A phrase that is itself negative ("không
    đạp", "no fetal movement") is matched as a whole, so its own "không" never denies it."""
    lowered = (text or "").lower()
    accentless = lowered == plain(lowered)
    form = plain if accentless else (lambda s: s.lower())
    negators = [form(n).split() for n in (negation or {}).get("negators", [])]
    fillers = {form(f) for f in (negation or {}).get("fillers", [])}
    affirmed = denied = False
    for p in phrases:
        for m in _rx(form(p)).finditer(lowered):
            clause = _CLAUSE.split(lowered[:m.start()])[-1]
            words = _WORD.findall(clause)
            i, skipped = len(words), 0
            while i and skipped < 4 and words[i - 1] in fillers:
                i, skipped = i - 1, skipped + 1
            if negators and any(n and words[max(i - len(n), 0):i] == n for n in negators):
                denied = True
            else:
                affirmed = True
    return affirmed, denied


def expand_short_no(text: str, k: dict | None = None) -> str:
    """D-112 (proposed): "ko", "k", "kh" … typed for "không" are read as "không" (or "khong" in a question without accents),
    so that "ko đạp" matches the danger phrase "không đạp" and "ko chảy máu" is denied like "không chảy máu" (D-91).
    Only for classifying: the LLM gets the question as typed. "vitamin k" stays."""
    forms = ((k or _lists()).get("negation") or {}).get("short_forms", [])
    if not forms or not text:
        return text
    word = "khong" if text.lower() == plain(text) else "không"
    alts = "|".join(re.escape(f) for f in sorted(forms, key=len, reverse=True))
    return re.sub(rf"(?<!\w)(?<!vitamin )(?:{alts})(?!\w)", word, text, flags=re.IGNORECASE)


def lookup(text: str, k: dict | None = None) -> dict | None:
    """FR-012: the data-lookup topic of a question ({"topic": …, "metric": …}), or None. A topic matches when the question
    has one of its words and every cue group of one of its "needs" lines (keywords.json → app_lookups)."""
    k = (k or _lists()).get("app_lookups")
    if not k:
        return None
    for t in k["topics"]:
        if has_any(text, t["words"]) and any(all(has_any(text, k["cues"][g]) for g in line) for line in t["needs"]):
            found = {"topic": t["topic"], **({"metric": t["metric"]} if "metric" in t else {})}
            # D-94: the period asked about, for trends and the diary ("tuần này", "hôm qua", "từ đầu thai kỳ"), and a count
            if t["topic"] in ("trend", "see_diary"):
                for when in ("yesterday", "today", "week", "all"):
                    if has_any(text, k["cues"].get(f"when_{when}", [])):
                        found["when"] = when
                        break
                if t["topic"] == "see_diary" and has_any(text, k["cues"].get("count", [])):
                    found["count"] = True
            if t["topic"] == "see_record" and has_any(text, k["cues"].get("clinical", [])):
                found["clinical"] = True                 # blood type, history, allergies: not shown in the app
            return found
    return None


def general_framing(text: str, k: dict | None = None) -> bool:
    """D-92 (proposed, BOT §10 Q18): the question asks about a danger sign in general, not about the mother right now.

    True when it says so ("mình hỏi chung", "just asking") or asks for knowledge about a third person or a case ("bà bầu
    bị chảy máu là dấu hiệu gì", "nếu vỡ ối thì cần làm gì") — and nothing in it says the sign is hers or happening now
    ("em bị", "mình đang", "từ sáng", "my"). A bare "chảy máu là bị gì?" is neither, so it keeps the danger notice."""
    g = (k or _lists()).get("general_framing")
    if not g:
        return False
    rest = (text or "").lower()
    for d in g["disclaimers"]:                       # "không phải em bị" says the opposite of "em bị"
        rest = re.sub(_pattern(plain(d) if rest == plain(rest) else d.lower()), " ", rest)
    if has_any(rest, g["first_person"]) or has_any(rest, g["current"]):
        return False
    return has_any(text, g["explicit"]) or (has_any(text, g["knowledge"]) and has_any(text, g["third_person"]))


def danger_topic(text: str) -> bool:
    """The question names a danger sign, affirmed or not (S-034 adds the hotline line under a general answer, D-92)."""
    k = _lists()
    return any(danger_hits(expand_short_no(text, k), k["danger_phrases"], k.get("negation")))


def cluster_hit(text: str, history: list[str] | None = None, k: dict | None = None) -> str | None:
    """D-117 (proposed): the name of a danger cluster (keywords.json → danger_clusters) when this message names one of
    its signs and, with the mother's earlier messages of the last hours (`history`), at least `min` of its groups are
    named — "đau đầu" today after "phù chân" yesterday. A sign denied in its clause ("không phù") does not count (D-91)."""
    k = k or _lists()
    c = k.get("danger_clusters") or {}
    neg = k.get("negation")
    for cl in c.get("clusters", []):
        now = {i for i, g in enumerate(cl["groups"]) if danger_hits(text, g, neg)[0]}
        if not now:
            continue
        seen = set(now)
        for earlier in history or []:
            earlier = expand_short_no(earlier, k)
            seen |= {i for i, g in enumerate(cl["groups"]) if danger_hits(earlier, g, neg)[0]}
        if len(seen) >= cl["min"]:
            return cl["name"]
    return None


def talk_mood(text: str, k: dict | None = None) -> str | None:
    """D-117 (proposed): the mother shares a feeling or her everyday life in pregnancy, or asks to chat (FR-013).
    Returns the mood heard — "low" (sad, worried, lonely), "positive", or "life" — or None."""
    c = (k or _lists()).get("companion") or {}
    if has_any(text, c.get("low", [])):
        return "low"
    if has_any(text, c.get("life", [])) or has_any(text, c.get("want_to_talk", [])):
        return "life"
    if has_any(text, c.get("positive", [])):
        return "positive"
    return None


def help_command(text: str, k: dict | None = None) -> bool:
    """D-111 (proposed): the whole message is a request for the guide ("/help", "help?", "trợ giúp", "?")."""
    commands = ((k or _lists()).get("small_talk") or {}).get("help_commands", [])
    msg = re.sub(r"\s+", " ", (text or "").strip().lower()).rstrip(".!")
    msg = msg if msg == "?" else msg.rstrip("?").strip()
    return any(msg in (c.lower(), plain(c)) for c in commands)


_BLOOD_PRESSURE = re.compile(r"(?<![\d/])\d{3}\s*/\s*\d{2,3}(?![\d/])")
_NUMBER = re.compile(r"([^\W\d_]*)\s*(?<![\w.,])\d+(?:[.,]\d+)?(?:\s*[-–]\s*\d+)?\s*([^\W\d_]*)")


_BODY = re.compile(r"\d\s*(?:kg|kgs|ký|kí|cân|g|gr|gam|gram|grams|cm|lbs?|pounds?)(?!\w)")


def own_reading(text: str, k: dict | None = None) -> bool:
    """BR-002 (D-178, proposed): the message tells a measured value of the mother or her baby ("huyết áp em 170/110").
    No limit is read here: whatever the value, a nurse answers. When it is not clear whose value it is, it counts as hers.
    D-225 (proposed): so does her or her baby's weight or length, and a finding of her own scan ("nước ối của em ít")."""
    o = (k or _lists()).get("own_readings")
    if not o:
        return False
    text = (text or "").lower()
    found = bool(_BLOOD_PRESSURE.search(text)) or has_any(text, o["metrics"]) and any(
        before not in o["before_not_reading"] and after not in o["units_not_reading"] for before, after in _NUMBER.findall(text))
    return (found and (has_any(text, o["own"]) or not has_any(text, o["general"]))
            or bool(_BODY.search(text)) and has_any(text, o["body"]) and has_any(text, o["own"])
            or has_any(text, o["findings"]) and has_any(text, o["finding_own"]))


def classify(text: str, history: list[str] | None = None) -> dict:
    """`history`: the mother's earlier messages of the last hours, read for the danger clusters (D-117)."""
    k = _lists()
    text = (text or "").replace("’", "'")              # a phone keyboard types can’t, the lists say can't (D-225)
    if help_command(text, k):                        # D-111: "/help" and the like, before anything else
        return {"category": "small_talk", "danger": False, "reply": "help"}
    text = expand_short_no(text, k)                  # "ko" → "không" (D-112)
    # D-178: "căng tức ngực" is breast fullness, not the danger sign "tức ngực"
    affirmed, denied = danger_hits(without(text, k.get("danger_exceptions", [])), k["danger_phrases"], k.get("negation"))
    general = (affirmed or denied) and general_framing(text, k)
    if affirmed and not general:
        return {"category": "needs_nurse", "danger": True}
    cluster = cluster_hit(text, history, k)
    if cluster and not general_framing(text, k):      # D-117: signs that together need a check right away
        return {"category": "needs_nurse", "danger": True, "cluster": cluster}
    mood = talk_mood(text, k)
    markers = k["personal_health_markers"]
    if mood:                                         # "em thấy cô đơn" is a feeling, not a health question (D-117)
        ignore = set((k.get("companion") or {}).get("talk_ignores", []))
        markers = [m for m in markers if m not in ignore]
    if not general and has_any(text, k.get("emotional_markers", [])):          # distress, violence, ending the pregnancy (D-93, D-117)
        return {"category": "needs_nurse", "danger": False, "reason": "distress"}
    if not general and (has_any(text, markers) or has_any(without(text, k.get("symptom_exceptions", [])), k["symptom_words"])
                        or has_any(text, k.get("nurse_requests", []))           # "gọi y tá cho em" → the nurse offer (D-93)
                        or (has_any(text, k.get("medicine_words", []))           # a medicine / vitamin / supplement and a decision
                            and has_any(text, k.get("medicine_decision", [])))):  # about taking it → the nurse offer (D-101)
        return {"category": "needs_nurse", "danger": False}
    found = lookup(text, k)
    if own_reading(text, k) and not (found or {}).get("topic", "").startswith("act_"):    # "gửi báo cáo 130/85" opens the form (D-93)
        return {"category": "needs_nurse", "danger": False}
    if found:
        if has_any(text, k["app_lookups"]["interpretation"]):     # what the value means → nurse (BR-002, BR-006)
            return {"category": "needs_nurse", "danger": False}
        return {"category": "lookup", "danger": False, "lookup": found}
    if has_any(text, (k.get("companion") or {}).get("fetal_sex", [])):   # D-117: never guessed (Vietnamese law), fixed reply
        return {"category": "small_talk", "danger": False, "reply": "fetal_sex"}
    if mood:                                         # FR-013 (D-117 proposed): the companion answers
        return {"category": "talk", "danger": False, "mood": mood}
    days = k.get("hospital_days_off", {})            # "khoa sản … cuối tuần": the hospital and a day off (D-226)
    if (has_any(text, k.get("hospital_info", []))    # prices, packages, address, hours: not in the app, never guessed (D-95)
            or has_any(text, days.get("place", [])) and has_any(text, days.get("day", []))):
        return {"category": "hospital_info", "danger": False}
    if has_any(text, k.get("small_talk", {}).get("help_about_bot", [])):   # "bạn giúp được gì cho mẹ bầu?" (D-111)
        return {"category": "small_talk", "danger": False, "reply": "help"}
    if not (denied or general) and not has_any(text, k["pregnancy_topics"]):    # a named danger sign is a pregnancy topic
        talk = k.get("small_talk", {})
        for reply in ("help", "identity", "thanks", "bye", "greeting"):   # only when nothing else is recognised (D-95, D-111)
            if has_any(text, talk.get(reply, [])):
                return {"category": "small_talk", "danger": False, "reply": reply}
        return {"category": "out_of_scope", "danger": False}
    return {"category": "general", "danger": False}


def follow_up(text: str, previous: dict | None, current: dict | None = None) -> dict | None:
    """D-95 (proposed): a question that only makes sense after the previous one in the same conversation. `previous` is
    that question's parsed_intent. Returns the classification to use instead, or None.
    - "Còn lần trước nữa?" after a metric → her latest readings of that metric;
    - "Còn cân nặng thì sao?" after a metric or a trend → the same question for the other metric;
    - "Giải thích rõ hơn" after a general answer → a general question (the LLM gets the earlier turns, FR-003); after a
      lookup → the nurse offer, because explaining her own values is the nurse's job (BR-002, BR-006);
    - D-112 (proposed): "Thế cua thì sao?" after a general answer ("Ăn thịt gà") → a general question, the LLM reads it
      with the earlier turns (FR-003). Only when the message alone is not recognised (`current` out of scope), so a
      greeting or a new topic keeps its own route."""
    k = _lists()
    f = k.get("follow_up")
    if not f or not previous:
        return None
    intent, topic, metric = previous.get("intent"), previous.get("topic"), previous.get("metric")
    if intent == "lookup" and metric and has_any(text, f["more_before"]):
        return {"category": "lookup", "danger": False, "lookup": {"topic": "readings", "metric": metric}}
    if intent == "lookup" and topic in ("metric", "trend", "readings") and has_any(text, f["switch"]):
        other = next((t["metric"] for t in k["app_lookups"]["topics"] if t["topic"] == "metric" and has_any(text, t["words"])), None)
        if other:
            return {"category": "lookup", "danger": False,
                    "lookup": {"topic": topic, "metric": other, **({"when": previous["when"]} if "when" in previous else {})}}
    if (intent == "general" and has_any(text, f["switch"])
            and (current or {}).get("category", "out_of_scope") == "out_of_scope"):
        return {"category": "general", "danger": False}
    if has_any(text, f["explain"]):
        if intent == "general":
            return {"category": "general", "danger": False}
        if intent == "lookup":
            return {"category": "needs_nurse", "danger": False}
    return None


def unclear_follow_up(text: str) -> bool:
    """A follow-up ("còn lần trước nữa?") with nothing before it to follow: ask for the whole question (D-95)."""
    f = _lists().get("follow_up") or {}
    return any(has_any(text, f.get(g, [])) for g in ("more_before", "switch", "explain"))
