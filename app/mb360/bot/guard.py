"""Output check of an LLM answer before the mother sees it (BOT BR-002, BR-005; spec-BOT §10 Q16).

The question is checked before the LLM (classify.py); this module checks the answer after it. An answer is held back,
and FALLBACK_TEXT is shown instead, when it
- gives a medicine dose ("500 mg", "2 viên"); a figure the knowledge-base entry itself gives in "miligam" is not one (D-225),
- states the hospital's opening hours, which the app does not hold (D-95, D-225),
- reads like a diagnosis of the mother ("chẩn đoán", "mẹ đang bị"),
- suggests a food or medicine on the watch list, unless the same sentence tells her to avoid or limit it,
- for a talk answer (FR-013, D-117 proposed): speaks like a partner or lover, or asks her to stay (BOT BR-007).

The word lists are in keywords.json under "answer_checks" — a team draft, Pending SME, like the question lists. The raw
answer and the reasons stay in AI_RESPONSE_LOG (FR-004), so a held-back answer can be reviewed."""
import re

from . import classify

FALLBACK_TEXT = "I can't give a safe answer to this question here. Please ask your doctor or a nurse."
_SENTENCE = re.compile(r"[.!?;\n]+")


def _checks() -> dict:
    return classify._lists().get("answer_checks", {})


def check(answer: str, talk: bool = False, reference: str = "") -> list[str]:
    """The reasons to hold the answer back; an empty list when it can be shown. `reference`: the entry the answer follows."""
    k, text, reasons = _checks(), answer or "", []
    doses = text
    for figure in re.findall(r"(\d+) miligam", reference):               # "200 miligam" of caffeine, written "200 mg" by the LLM
        doses = re.sub(rf"(?<![\d.,]){figure}\s*mg\b", " ", doses, flags=re.IGNORECASE)
    if any(re.search(p, text, re.IGNORECASE) for p in k.get("hospital_patterns", [])):
        reasons.append("hospital")
    if talk and classify.has_any(text, k.get("talk_phrases", [])):
        reasons.append("companion")
    if talk and classify.has_any(text, k.get("talk_illness", [])):          # D-152: BR-007, never names a mental illness
        reasons.append("illness")
    if any(re.search(p, doses, re.IGNORECASE) for p in k.get("dose_patterns", [])):
        reasons.append("dose")
    if classify.has_any(text, k.get("diagnosis_phrases", [])):
        reasons.append("diagnosis")
    avoid = k.get("avoid_words", [])
    for sentence in _SENTENCE.split(text):
        if classify.has_any(sentence, k.get("watch_list", [])) and not classify.has_any(sentence, avoid):
            reasons.append("watch_list")
            break
    return reasons
