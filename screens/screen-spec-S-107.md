# Screen Spec: S-107 Mothers after a visit

| Field | Value |
|---|---|
| Screen ID | `S-107` (new ID, not in the DBIZ2 Screen List — D-175; chosen for Sang, 22/12/2026; screens owner Chi to confirm) |
| Screen name | Mothers after a visit (state 1: list; state 2: review of one mother's instructions) |
| Actor | Doctor (web) |
| Priority | Should |
| Belongs to module | `spec-CLI.md` (FR-025, FR-048, BR-030) |
| Mockup image | `img/S-107.png` (both states; screenshots of the built app with sample data, 27/12/2026; Chi to review); first wireframes: `img/CLI-FR-048-proposed.png` (state 1), `img/S-064D-review-proposed.png` (state 2) |
| Status | Built 22/12/2026 (D-175) |

## 1. Purpose

After each visit the doctor decides what the mother keeps watching at home, whether or not she has a case.

**Shown when:** a doctor clicks "Mothers after a visit" in the sidebar (state 1), "View ›" on a row, or "Continue, edit or stop ›" on `S-064D` (state 2).

**The user leaves this screen when:** another sidebar item is clicked; from state 2, "← Mothers after a visit" or "Cancel" goes back to state 1.

## 2. Mockup

![S-107, built](img/S-107.png)

The wireframes of the proposal:

![State 1](img/CLI-FR-048-proposed.png)

![State 2](img/S-064D-review-proposed.png)

The built page has no record number, and adds the mark #5.

### As built (28/12/2026)

![S-107, current app](img/app/S-107.jpg)

Screenshot of the app with sample data. State 1 above, state 2 below.

- State 2 has the visit she booked with an invitation to come earlier (D-201, proposed) and the summary of past visits (D-220, proposed).

## 3. Element inventory

| # | Element | Type | Content / data source | Required | Validation |
|---|---|---|---|---|---|
| 1 | Sentence under the title | Text | static: without a choice, the earlier instructions stay | No | — |
| 2 | Row: mother, week, latest visit date | Table row | User Account, Pregnancy Profile, Visit; "No visit yet." when there is none | Yes | mothers of BR-010 only; those with mark #5 first, then the newest visit |
| 3 | Active instructions with "Assigned dd/mm/yyyy" | Text | Watch-Flag | No | "No instructions." when none |
| 4 | "Instructions to review" | Label | computed (BR-030): an instruction is from before her latest visit | No | — |
| 5 | "Past the week N check-up, no new visit" | Label | computed (BR-030): a routine check-up (`spec-APT.md` BR-005) passed since the instruction was assigned | No | never together with #4 |
| 6 | State 2: each instruction with its note, newest value and threshold label; **Continue / Edit / Stop** | Radio buttons | Watch-Flag, Health Metric Record, THRESHOLD_RULE | No | nothing chosen in advance |
| 7 | State 2: note, guidance template, custom text | Form | shown for "Edit" and "Add another metric" | No | text ≤ 1000 characters (D-46) |
| 8 | State 2: "The newest value is outside the threshold. I still want to stop this metric." | Checkbox | shown for "Stop" when the newest value is outside the threshold | Yes, then | not ticked: nothing is saved |
| 9 | "Save instruction" / "Cancel" | Buttons | save writes every choice together, or none | Yes | — |
| 10 | State 2: due date, responsible doctor, values and conclusion of the latest visit | Cards | Pregnancy Profile, Patient Assignment, Visit | No | read-only |

## 4. States

| State | What the user sees | Trigger |
|---|---|---|
| Empty | "No mother in your care has had a visit yet." | no mother to list |
| Saved | "Instructions saved." | at least one choice saved |
| Refused | the reason above the form; what was typed stays | a stop not confirmed; text too long; the instructions changed on another screen |
| Not allowed | 403 | a nurse, or a doctor who does not care for her |

## 5. Open questions

- The clinical choices: `spec-CLI.md` §10 Q41 (1) – (3), not confirmed by a doctor.
- The check-up weeks are a placeholder until Thu Cuc gives its own schedule: `spec-APT.md` §10 Q12.

## Proposed D-201 — the mother's visits (26/12/2026)

First card of state 2, "Lịch khám của mẹ": the visit she booked with "Còn n ngày"; a message (filled in, editable), the picker of S-064D without "Khám ngay", "Gửi cho mẹ" (off until a day is chosen). When an invitation is open: its day and "Mẹ chưa đặt" / "Mẹ đã đặt"; "Mời ngày khác" sends a new one, which replaces it.

## Proposed D-220 — past visits (27/12/2026)

State 2, under "Latest visit":

| Element | Content | Rule |
|---|---|---|
| "Summary of n visits" | Dates of the first and the latest visit; for each metric the first and the latest value, and every value outside its threshold in the warning colour with its label; "No visit reading was outside the thresholds." when there is none; then the conclusion and note of each visit, newest first | FR-050, BR-032; not shown with fewer than two visits |
