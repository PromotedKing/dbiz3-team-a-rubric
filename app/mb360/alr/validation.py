"""S-025A form rules: ALR FR-011, FR-013, FR-014, BR-006, BR-017.

Valid ranges (D-123 proposed, QA BUG-14 / BUG-15; ALR §10 Q9 and D-16 still Pending SME) come from the "Valid range"
rows of THRESHOLD_RULE, passed in by the caller; this module holds no clinical number."""
from datetime import datetime

from .. import numbers
from .thresholds import URINE_SCALE

GROUP2 = ("Blood pressure", "Blood glucose", "Urine protein")
NO_SYMPTOMS = "No symptoms"
FEVER = "Fever of 38 °C or higher"
SYMPTOMS = [NO_SYMPTOMS, "Vaginal bleeding", "Severe abdominal pain", "Waters breaking or fluid leakage",
            "Severe headache, dizziness or blurred vision", "Absence of fetal movement",
            # D-123 (proposed, QA BUG-13): CDC Hear Her urgent warning signs, WHO PCPNC danger signs, RCOG GTG 57, ACOG PB 222
            "Fewer fetal movements than usual", "Contractions before 37 weeks", FEVER, "Fits or fainting",
            "Difficulty breathing or chest pain", "Sudden swelling of the face or hands", "Pain in the upper abdomen or under the ribs",
            "Palpitations", "Other"]
GLUCOSE_CONTEXTS = ("fasting", "post_1h", "post_2h")
FORM_TIME = "%Y-%m-%dT%H:%M"   # HTML datetime-local


def parse_time(text: str) -> datetime:
    return datetime.strptime(text, FORM_TIME)


OUT_OF_RANGE = "Check the value: it is outside {low}–{high} {unit}."
DIASTOLIC_NOT_LOWER = "The diastolic value must be lower than the systolic value."
BEFORE_PREGNANCY = "The measured time cannot be before this pregnancy began."


def in_range(value: float, field: str, ranges: dict | None) -> bool:
    bounds = (ranges or {}).get(field)
    return bounds is None or bounds[0] <= value <= bounds[1]


def range_error(field: str, ranges: dict, unit: str) -> str:
    low, high = ranges[field]
    return OUT_OF_RANGE.format(low=f"{low:g}".replace(".", ","), high=f"{high:g}".replace(".", ","), unit=unit)


def validate(form: dict, active_metrics: set[str], now: datetime | None = None, ranges: dict | None = None,
             earliest: datetime | None = None) -> dict[str, str]:
    """`ranges`: thresholds.valid_ranges (D-123); `earliest`: the first day of this pregnancy (EDD − 280 days)."""
    errors: dict[str, str] = {}
    metric = form.get("metric") or ""
    if metric != "Symptom" and metric not in active_metrics:
        errors["metric"] = "Choose a metric from your Doctor's instructions, or report symptoms."

    symptoms = list(form.get("symptoms") or [])
    if not symptoms:
        errors["symptoms"] = "Please select your symptoms"
    elif any(s not in SYMPTOMS for s in symptoms):
        errors["symptoms"] = "Choose symptoms from the list."
    elif NO_SYMPTOMS in symptoms and len(symptoms) > 1:
        errors["symptoms"] = '"No symptoms" cannot be combined with other symptoms.'

    other = (form.get("other_symptom_text") or "").strip()
    if "Other" in symptoms and not other:
        errors["other_symptom_text"] = "Describe the other symptom."
    elif other and "Other" not in symptoms:
        errors["other_symptom_text"] = 'Only when "Other" is selected.'
    elif len(other) > 100:
        errors["other_symptom_text"] = "At most 100 characters."

    measured = form.get("measured_at") or ""
    try:
        when = parse_time(measured)
        # HLT §6 / schema ck_hmr_measured_before_created: a measurement is recorded after it is taken.
        if now is not None and when > now:
            errors["measured_at"] = "The measured time cannot be later than now."
        elif earliest is not None and metric != "Symptom" and when < earliest:   # QA BUG-15 (D-123)
            errors["measured_at"] = BEFORE_PREGNANCY
    except ValueError:
        errors["measured_at"] = "Enter the measured time."

    if metric == "Blood pressure":
        for field in ("systolic", "diastolic"):
            text = (form.get(field) or "").strip()
            if not (text.isascii() and text.isdigit() and len(text) <= 4):      # int() fails on thousands of digits (review 22/12/2026)
                errors[field] = "Enter a whole number (mmHg)."
            elif int(text) == 0:                            # QA BUG-31: 0 is not a reading
                errors[field] = numbers.NOT_POSITIVE
            elif not in_range(int(text), field, ranges):    # QA BUG-14 (D-123): 1200/80 is a typing mistake
                errors[field] = range_error(field, ranges, "mmHg")
        if not errors.get("systolic") and not errors.get("diastolic") and int(form["diastolic"]) >= int(form["systolic"]):
            errors["diastolic"] = DIASTOLIC_NOT_LOWER
    elif metric == "Blood glucose":
        value, error = numbers.read(form.get("value"))     # "5,3" as 5.3; no inf, nan, 1e3 or ≤ 0 (QA BUG-21, BUG-31)
        if error == numbers.NOT_POSITIVE:
            errors["value"] = error
        elif error or value is None:
            errors["value"] = "Enter a number (mmol/L)."
        elif not in_range(float(value), "glucose", ranges):
            errors["value"] = range_error("glucose", ranges, "mmol/L")
        if form.get("glucose_context") not in GLUCOSE_CONTEXTS:
            errors["glucose_context"] = "Choose the measurement time."
    elif metric == "Urine protein":
        if form.get("level") not in URINE_SCALE:
            errors["level"] = "Choose a level."
    return errors
