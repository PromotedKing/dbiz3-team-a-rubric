# Screen Spec: S-061D Case list — Doctor

| Field | Value |
|---|---|
| Screen ID | `S-061D` (Doctor version of `S-061`; the "D" suffix follows the precedent of `S-025A`) |
| Screen name | Case list — doctor, web (called "Cases to handle" until D-184; DBIZ2 name: Doctor Dashboard Screen) |
| Actor | Doctor (web) |
| Priority | Should |
| Belongs to module | `spec-CLI.md` |
| Mockup image | `img/S-061D.png` — redrawn 23/12/2026 after D-184 (D-185) |
| Status | Draft (created 17/11/2026 — split of the Nurse and Doctor screens, D-103 – D-106 proposed; rewritten 23/12/2026 for D-184, D-185) |

> **Split of the Nurse and Doctor screens (17/11/2026, D-103 – D-106, proposed):** this file was split out of `screen-spec-S-061.md`, which now describes the Nurse only. Rules come from `spec-CLI.md` v1.9.0-draft (BR-004, BR-010, BR-011).

> **Doctor's canvas (D-184, built) and redrawn mockup (D-185), 23/12/2026:** the mockup and §1 – §9 describe the list as built. Rules: `spec-CLI.md` v1.22.1 §7.8. Ánh + Chi to confirm the mockup, Trung the rules.

## 1. Purpose

The doctor's list of every case passed or given to him: how urgent it is, what the problem is, who passed it on, how long he has left and the one thing to do next. His first page is "My work" (no Screen ID yet, `spec-CLI.md` Q37); this list is the second menu page.

**Shown when:** the doctor clicks "Case list" in the menu, or "All cases ›" on `S-064D`.

**The user leaves this screen when:** they open a case (→ `S-064D`), or click "My work" or "Notifications" (`S-059`).

## 2. Mockup

![S-061D](img/S-061D.png)

The dashed boxes and the titles in square brackets are notes, not part of the screen. Names and values are invented.

### As built (28/12/2026)

![S-061D, current app](img/app/S-061D.jpg)

Screenshot of the app with sample data. The doctor's Case list, with one High case.

- His first page is [My work](img/app/web-doctor-my-work.jpg) (D-184, proposed).

The image above it is the earlier drawing; Ánh and Chi to review this one.

## 3. Element inventory

| # | Element | Type | Content / data source | Required | Validation |
|---|---|---|---|---|---|
| 1 | Logo and menu: "My work", "Case list" (selected), "Notifications" | Navigation | number on "Case list": his Urgent cases that wait; on "Notifications": what waits for him | Yes | — |
| 2 | His name, "Doctor on duty", language button, "Sign out" | Card + Buttons | Staff — full name, `on_duty`; no hour is shown (Q43 (4)) | Yes | matches the signed-in user (BR-005) |
| 3 | "Updates by itself · HH:mm", "Refresh", sound switch for Urgent cases | Text + Buttons | time of the last update | No | — |
| 4 | Title "Case list" + "Every case passed or given to you." | Header | static | No | — |
| 5 | Tabs "To handle", "Waiting to be closed", "Resolved", "All", each with a number | Tabs (single select) | computed from the case, its moves and the answers | Yes | default "To handle" |
| 6 | Filters "Source", "Level", "Day" | Dropdowns | Case — `case_source`; level; day the case was closed | No | "Day" never hides a case that is not closed |
| 7 | "Sort" | Dropdown | "Due soonest" or "Newest" | No | default "Due soonest" on "To handle" |
| 8 | "Level" column | Label | Urgent, High or Routine (BR-016) | — | text, not only colour |
| 9 | "Mother" column | Text | name, week, medical record number | — | the number is left out when she has none |
| 10 | "Problem" column | Link | symptoms, or value with its threshold label; the question for a chatbot case | — | "Above threshold" only from THRESHOLD_RULE |
| 11 | "Status" column | Label | "Waiting to be accepted", "Waiting for a reply", "Answered", "Resolved" | — | — |
| 12 | "Passed on by" column + tag "For Dr. …" | Text + Label | the nurse who passed it on, or why the system gave it to him; the tag when the mother's own doctor is Away (FR-027) | — | — |
| 13 | "Answer by" column | Text | time left to accept or to answer, when it came, reminders sent; then whether the mother opened the answer; then when it was closed | — | minutes from RESPONSE_RULE |
| 14 | One button per row | Button | "Accept case", "Reply to the mother", "Open and close" or "View case" | Yes | — |
| 15 | "Pass to another doctor" | Link button | only an Urgent case he has not accepted (FR-045) | No | — |
| 16 | Line under the table: the answer limit of each level | Text | RESPONSE_RULE — `act_within_min` | No | never written in the screen |
| 17 | Empty state | Text | "No cases to handle." or "No case in this tab." | — | — |

## 4. States

| State | What the user sees | Trigger |
|---|---|---|
| To handle (shown in mockup) | cases to accept and to answer, the one due first on top; Urgent rows are marked | default |
| Waiting to be closed (shown) | answered cases: "Waiting for the mother to open it" + "View case", or "Waiting for you to close it" + "Open and close" | tab |
| Resolved (shown) | closed cases, when and by whom | tab |
| Covering for a doctor (shown) | the tag "For Dr. …" | the mother's own doctor is Away |
| Past the time | "Past the time to answer"; the case is with the head nurse, and he can still answer (BR-028) | the limit has passed |
| Empty (shown) | #17; with cases hidden by a filter, their number and "Show all ›" | no case in the tab |
| Loading / Error | shared skeleton; shared error component + "Retry" (D-27) | loading / loading fails |

## 5. Interactions and navigation

| # | Element | User action | System response | Goes to screen |
|---|---|---|---|---|
| 1 | Tab, filter, sort | click / select | shows the matching cases (FR-002, FR-020) | stays |
| 2 | "Accept case" | click | the case is his; it waits for his answer | `S-064D` |
| 3 | "Pass to another doctor" | click | goes to the next doctor step at once (FR-045); the case opens | `S-064D` |
| 4 | "Reply to the mother" | click | opens the case at the answer box | `S-064D` |
| 5 | "Open and close", "View case", the problem | click | opens the case | `S-064D` |
| 6 | Language button | click | switches Vietnamese / English (FR-028) | stays |

## 6. Screen-level rules

| Rule ID | Rule | Source |
|---|---|---|
| SR-001 | The list holds only the cases passed or given to him. Cases of his own mothers that a nurse still handles are not listed; he can open them by link. | `spec-CLI.md` BR-010, Q43 (2); D-185 |
| SR-002 | A case that is not closed always shows, whatever the "Day" filter. | `spec-CLI.md` §7.8 |
| SR-003 | A row has one button: the next step of that case. | D-184 |
| SR-004 | Every number of minutes comes from RESPONSE_RULE. | `spec-CLI.md` BR-017, BR-028 |
| SR-005 | "Opened" means: she opened the notice or the page of her report with the answer, or tapped "Understood". | D-181, D-185 |

## 7. Linked requirements

| FR ID (from the module spec) | What this screen does for it |
|---|---|
| FR-002, FR-020 (`spec-CLI.md`) | Case list, tabs and filters |
| FR-006 | Opens the case on `S-064D` |
| FR-027 | Tag "For Dr. …" |
| FR-028 | Language button |
| FR-039, FR-045 | Accept, or pass to another doctor |
| FR-047 | Number of reminders in "Answer by" |

## 8. Responsive and accessibility notes

- Web screen, drawn at 1480 px; checked in the app down to 500 px.
- Level, status and time left are always written in words.

## 9. Open questions

| # | Question | Blocking? | Status |
|---|---|---|---|
| 1 | Screen ID of "My work", and mockups of "My work" and the doctor's `S-059`. | No | Open (`spec-CLI.md` Q37; Ánh, Chi) |
| 2 | Until when a doctor is on duty. | No | Open: needs the hospital's duty roster (`spec-CLI.md` Q40 (2), Q43 (4)) |

---

## Completion checklist

- [x] The mockup is a separate image file, named with the Screen ID (`img/S-061D.png`).
- [x] Every visible element in the mockup appears in the element inventory.
- [x] Every input element has a validation rule — filters and sort only.
- [x] All states are filled in.
- [x] Every navigation target is a Screen ID that exists in the Screen List, or is flagged (§9 #1).
- [x] Every element that displays data names its source, matching the module spec.
- [ ] Ánh + Chi confirmed the mockup.

## D-175 — instructions follow each visit (built 22/12/2026)

- "Mothers after a visit" (opened from "My work" since D-184, no longer a menu item) (`spec-CLI.md` FR-048). It opens a list of the mothers in his care, newest visit first: name, week, latest visit date, active instructions, and "Instructions to review" where BR-030 says so. A row opens the review; no case is needed.
- Built without the record number shown on the wireframe; the page also says that without a choice the earlier instructions stay. Wireframe (Chi to review): `img/CLI-FR-048-proposed.png`. The page is `S-107` (`screen-spec-S-107.md`).

![Mothers after a visit, proposed](img/CLI-FR-048-proposed.png)
