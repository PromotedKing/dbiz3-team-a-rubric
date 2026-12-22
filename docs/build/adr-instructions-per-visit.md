# ADR: Doctor's instructions follow each visit (D-175)

**Status:** approved by Sang and built, 22/12/2026 (`specs/018-cli-instruction-review`). Ánh (HLT), Trung (CLI), Tâm (ALR), Chi (S-010) and a doctor still to review.

## Context

A doctor chooses which of the three Group 2 metrics (blood pressure, blood glucose, urine protein) a mother watches at home. Before this change:

- a new instruction is saved with no visit, and there is no way to stop one (`cli/instructions.py`);
- the form is only on a case page, so a mother with no case cannot be given one;
- she is not told when an instruction is added or changed;
- since D-164 she may report a metric with no instruction, but the value is still stored as "Doctor-assigned" (`alr/reports.py`).

## Decision

After each visit the doctor chooses **Continue**, **Edit** or **Stop** for each active instruction, or adds one. What stays active belongs to that visit. If he chooses nothing, the earlier instructions stay. The rules are in `spec-CLI.md` BR-030 and `spec-HLT.md` BR-010.

## Options compared

| Option | For | Against |
|---|---|---|
| **A. Review after each visit; the old one stays until a doctor chooses (chosen)** | Matches the MVP text "After a visit, the doctor may attach a watch-flag"; no mother is dropped by accident | One more step for the doctor; an old instruction can stay too long if he never reviews it |
| B. Every visit clears the instructions | The list always matches the latest visit | A mother with high blood pressure stops being watched if the doctor forgets; breaks ALR BR-001 |
| C. An end date on each instruction | Old ones end by themselves | Also stops without a doctor; needs a new column and a clinically agreed length |
| D. Keep today's behaviour and add only "Stop" | Smallest change | Still not linked to a visit; a mother with no case still cannot be given one |

## Clinical choices for the MVP

Sang left these three to Claude Code. **No doctor has confirmed them**; ask one before use with real patients (`spec-CLI.md` §10 Q41).

| Question | Choice | Why |
|---|---|---|
| Who reviews? | Her responsible doctor; the doctor on duty while he is Away | The data model does not store who examined her. UCLH: the woman and [her doctor decide the plan together](https://uclh.nhs.uk/patients-and-visitors/patient-information-pages/pregnancy-and-postpartum-hypertension-service-home-blood-pressure-monitoring) |
| A time limit? | None; the date is always shown, and a mark appears when a routine check-up passed without a new visit | A missed visit must not end the watching of a mother at risk. Scottish guidance: [home monitoring does not replace an appointment](https://rightdecisions.scot.nhs.uk/maternity-gynaecology-guidelines/maternity/antenatal-general/home-blood-pressure-and-urinalysis-monitoring-obstetrics-931) |
| A reason for Stop? | No text; a confirmation when the newest value is outside the threshold | The reason belongs in the hospital record; the confirmation prevents a slip at the moment it matters most |

The search found no guideline that states a time limit, or when a doctor may stop home monitoring while a reading is high. Those two choices are the team's, on the safer side.

## Impact

| Part | Change | Owner |
|---|---|---|
| `cli/instructions.py`, `cli/routes.py`, `case.html` | Continue, Stop, a new row for each save, latest visit | Trung |
| New page "Mothers after a visit" | FR-048 and a menu entry for doctors | Trung; Chi for the mockup |
| `cli/case_detail.py` | Metric history reads every Group 2 value | Trung |
| `alr/reports.py` | "Self-entered" when there is no active instruction | Tâm |
| `hlt/dashboard.py` | The newest reported value includes "Self-entered" for Group 2 | Ánh |
| `alr/notifications.py`, `report_form.html`, `health.html`, `instructions.html` | Notice of a change, order of the metrics, date of each instruction | Tâm, Ánh |
| `audit.py` | The log also accepts a mother with no case | Trung |
| Screen specs, UI label reference, screen list, usage flow | Text updated; two wireframes in `screens/img/` (`*-proposed.png`) to review | Ánh, Chi |
| Data model | Text updated: FR-048 in the CRUD matrix, source of `visit_id`, DM-15, DM-21 | Sang |
| Schema, seed | **None**: `visit_id`, `active` and "Self-entered" already exist, and one active row per metric is already enforced | — |

**Read, no change needed:** the chatbot lookup, Home and Profile read active instructions by mother and metric. The adherence figure on the Measures page counts only active instructions, so a stopped metric leaves that figure.

## Risks

- **A value hidden from clinical staff.** If `alr/reports.py` changed without `case_detail.py`, a reported value would disappear from the doctor's chart. Both ship in the same pull request, with a test: a report above threshold on a metric with no instruction opens a case **and** shows in the metric history.
- **An instruction nobody reviews.** It stays active, marked "Instructions to review" once she has a newer visit, or "Past the week N check-up, no new visit" when she misses a routine one. The check-up weeks are the WHO 2016 model already shown on Home (D-129), a placeholder until Thu Cuc gives its own (APT §10 Q12). The app does not know of a visit at another hospital.
- **Going back.** No migration, so the code can be reverted. Values already stored as "Self-entered" would then be missing from the old doctor's chart. On the demo the next deploy resets the data.

## Still open

1. A doctor confirms the three clinical choices above.
2. Chi confirms the Screen ID `S-107`, its wireframes, and the notice of a change that ignores the S-010 switch (ACC §10 Q25). Sang decided them on 22/12/2026.

For a demo, visits are seed data (D-59). The sample mother has a blood-glucose instruction from an earlier visit, so she is listed with "Instructions to review".
