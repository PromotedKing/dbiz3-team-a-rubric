"""ALR BR-008 (routing after "Submit report") with BR-002 and BR-007."""
from .thresholds import ABOVE, BELOW
from .validation import NO_SYMPTOMS


def route(label: str, symptoms: list[str]) -> tuple[str, str | None]:
    """Return (target screen, case source or None)."""
    has_symptom = any(s != NO_SYMPTOMS for s in symptoms)
    if label == ABOVE:
        return "S-028", "Metric report"      # branch 1, with or without symptoms (D-32)
    if label == BELOW:                       # D-123 (proposed, QA BUG-09): a low reading also goes to the nurse,
        return "S-026", "Metric report"      # but "Alert" / S-028 stays for above threshold only (BR-010)
    if has_symptom:
        return "S-026", "Symptom"            # branch 2 (BR-007)
    return "S-027", None                     # branch 3: no case, no status
