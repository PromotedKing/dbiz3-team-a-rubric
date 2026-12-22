# ADR: Doctor's instructions follow each visit (D-175)

**Status:** proposed by Sang, 22/12/2026. Not built. Ánh (HLT), Trung (CLI), Tâm (ALR), Chi (S-010) and a doctor to review.

## Context

A doctor chooses which of the three Group 2 metrics (blood pressure, blood glucose, urine protein) a mother watches at home. In the app today:

- a new instruction is saved with no visit, and there is no way to stop one (`cli/instructions.py`);
- the form is only on a case page, so a mother with no case cannot be given one;
- she is not told when an instruction is added or changed;
- since D-164 she may report a metric with no instruction, but the value is still stored as "Doctor-assigned" (`alr/reports.py`).

## Decision

After each visit the doctor chooses **Continue**, **Edit** or **Stop** for each active instruction, or adds one. What stays active belongs to that visit. If he chooses nothing, the earlier instructions stay. The rules are in `spec-CLI.md` BR-030 and `spec-HLT.md` BR-010.

## Options compared

| Option | For | Against |
|---|---|---|
| **A. Review after each visit; the old one stays until a doctor chooses (proposed)** | Matches the MVP text "After a visit, the doctor may attach a watch-flag"; no mother is dropped by accident | One more step for the doctor; an old instruction can stay too long if he never reviews it |
| B. Every visit clears the instructions | The list always matches the latest visit | A mother with high blood pressure stops being watched if the doctor forgets; breaks ALR BR-001 |
| C. An end date on each instruction | Old ones end by themselves | Also stops without a doctor; needs a new column and a clinically agreed length |
| D. Keep today's behaviour and add only "Stop" | Smallest change | Still not linked to a visit; a mother with no case still cannot be given one |

## Impact

| Part | Change when built | Owner |
|---|---|---|
| `cli/instructions.py`, `cli/routes.py`, `case.html` | Continue, Stop, a new row for each save, latest visit | Trung |
| New page "Mothers after a visit" | FR-048 and a menu entry for doctors | Trung; Chi for the mockup |
| `cli/case_detail.py` | Metric history reads only "From visit" and "Doctor-assigned" today; it must read every Group 2 value | Trung |
| `alr/reports.py` | "Self-entered" when there is no active instruction | Tâm |
| `hlt/dashboard.py` | The newest reported value is looked up by "Doctor-assigned"; it must include "Self-entered" for Group 2 | Ánh |
| `alr/notifications.py`, `report_form.html`, `health.html`, `instructions.html` | Notice of a change, order of the metrics, date of each instruction | Tâm, Ánh |
| `audit.py` | The log takes a case today; it must also accept a mother with no case | Trung |
| Screen specs, UI label reference, screen list, usage flow | Text updated with this proposal, marked "not built"; two proposed wireframes in `screens/img/` (`*-proposed.png`) to review | Ánh, Chi |
| Data model | Text updated with this proposal: FR-048 in the CRUD matrix, source of `visit_id`, DM-15, DM-21 | Sang |
| Schema, seed | **None**: `visit_id`, `active` and "Self-entered" already exist, and one active row per metric is already enforced | — |

**Read, no change needed:** the chatbot lookup, Home and Profile read active instructions by mother and metric. The adherence figure on the Measures page counts only active instructions, so a stopped metric leaves that figure.

## Risks

- **A value hidden from clinical staff.** If `alr/reports.py` changes before `case_detail.py`, a reported value would disappear from the doctor's chart. They ship in the same pull request, with a test: a report above threshold on a metric with no instruction opens a case **and** shows in the metric history.
- **An instruction nobody reviews.** It stays active, marked "Instructions to review". A time limit is a clinical question (CLI §10 Q41).
- **Going back.** No migration, so the code can be reverted. Values already stored as "Self-entered" would then be missing from the old doctor's chart. On the demo the next deploy resets the data.

## Order of work after approval

1. A doctor and the file owners answer HLT Q19, DM-21, CLI Q41 and ACC Q25.
2. Review the two proposed wireframes; give the new page a Screen ID.
3. Source label with every place that reads it (one pull request).
4. Continue, Edit, Stop and the page "Mothers after a visit".
5. Notice, order of the metrics and dates for the mother.

For a demo, visits are seed data (D-59). The sample mother already has a blood-glucose instruction from an earlier visit, so she would be listed as "Instructions to review".
