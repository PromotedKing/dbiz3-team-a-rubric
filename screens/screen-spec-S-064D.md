# Screen Spec: S-064D Mother quick profile — Doctor

| Field | Value |
|---|---|
| Screen ID | `S-064D` (Doctor version of `S-064`; the "D" suffix follows the precedent of `S-025A`) |
| Screen name | Mother quick profile + case handling, web — Doctor (DBIZ2 name: Patient Snapshot Screen) |
| Actor | Doctor (web) |
| Priority | Should |
| Belongs to module | `spec-CLI.md` |
| Mockup image | `img/S-064D.png` — redrawn 23/12/2026 after D-184, with every step and the chatbot case (D-185) |
| Status | Draft (created 17/11/2026 — split of the Nurse and Doctor screens, D-103 – D-106 proposed; rewritten 23/12/2026 for D-184, D-185) |

> **Split of the Nurse and Doctor screens (17/11/2026, D-103 – D-106, proposed):** this file was split out of `screen-spec-S-064.md`, which now describes the Nurse only. Rules come from `spec-CLI.md` v1.9.0-draft (BR-004, BR-010 – BR-013).

> **Doctor's canvas (D-184, built) and redrawn mockup (D-185), 23/12/2026:** the mockup and §1 – §9 describe the page as built. Rules: `spec-CLI.md` v1.22.1 §7.8. Ánh + Chi to confirm the mockup, Trung the rules, Tâm the guidance.

## 1. Purpose

One case from the moment it reaches the doctor until he closes it, with what he needs to know about the mother beside it. The page always says what the next step is: accept (or pass on), answer, wait until the mother opens the answer, close.

**Shown when:** the doctor opens a case from "My work", `S-061D`, `S-059`, a reminder or the red line.

**The user leaves this screen when:** they open another case on the left, click "All cases ›" (`S-061D`) or a menu item.

## 2. Mockup

![S-064D](img/S-064D.png)

Top: an Urgent case that waits for his answer. Below, under titles in square brackets: the middle column at the other steps, then the blocks that open and the variants. The titles in brackets and the dashed box are notes, not part of the screen. Names and values are invented.

### As built (28/12/2026)

![S-064D, current app](img/app/S-064D.jpg)

Screenshot of the app with sample data. The doctor's case page, before he answers.

- "Invite the mother to a visit" is part of the guidance (D-201, proposed).
- The tab "Pregnancy" has the summary of past visits (D-220, proposed); it is not in the image.

The image above it is the earlier drawing; Ánh and Chi to review this one.

## 3. Element inventory

| # | Element | Type | Content / data source | Required | Validation |
|---|---|---|---|---|---|
| 1 | Menu, his name card, top bar | Navigation | as `S-061D` #1 – #3 | Yes | — |
| 2 | Red line: another Urgent case + one button | Banner | his other Urgent cases, to accept first (BR-016) | No | hidden when there is none |
| 3 | Left list "To handle" + "All cases ›" | List | his open cases: mother, level, time left; this case is marked | Yes | — |
| 4 | Header: name, week, record number, doctor in charge, level, status | Card | Pregnancy Profile, Patient Assignment, Case | Yes | "On duty for Dr. …" when he covers an Away doctor (FR-027) |
| 5 | Time line, or "Reminder n · This case has waited …" | Banner | RESPONSE_RULE, the start of the current limit (BR-029) | No | only while the case waits for him |
| 6 | "Next step" + its buttons | Card + Buttons | accept / answer / close / closed / view only | Yes | "Close case" stays off until a doctor has answered (BR-012) |
| 7 | "Pass to another doctor" | Link button | FR-045 | No | only an Urgent case he has not accepted |
| 8 | "The mother's report" | Card | source, time, symptoms, value, threshold label, alarm symptom, mother's note, her other open cases | Yes | "Above threshold" only from THRESHOLD_RULE |
| 8A | Same block for a chatbot case | Card | the whole conversation, the question passed on is marked (BR-009) | — | read-only |
| 9 | "Nurse … passed the case to you" | Card | who, when, why it had to go to a doctor, what the nurse wrote to the mother | No | hidden when no nurse passed it on |
| 10 | "Send guidance to the mother" | Textarea + Button | Staff Response — `custom_text`; no template list (Q43 (3)) | Yes (on send) | 1 – 1000 characters (D-46), with a counter |
| 11 | "The mother has not opened the guidance" | Banner | sent at, minutes since | No | hidden once she opened it, or when her notifications are off |
| 12 | "Guidance already sent" + "The mother opened it HH:mm" + "Mother understood · HH:mm" | Card | Staff Response; Notification — `read_at` | No | — |
| 13 | "Send more guidance" | Expandable form | as #10 | No | until the case is closed |
| 14 | "Instructions for the mother to follow": metric, note, "Cancel", "Save instruction" | Expandable form | Watch-Flag — metric (Group 2 only), note (FR-025) | No | doctor only; note length `[NEEDS CLARIFICATION]` |
| 15 | Tab "Pregnancy" | Tab | last visit, week, due date, doctor's instructions + "Continue, edit or stop ›" (`S-107`), history, visits, mood when she agreed to share it | No | — |
| 16 | Tab "Measures" | Tab | chart of the reported metric with its threshold line, table with a source label (FR-008) | No | — |
| 17 | Tab "Course" | Tab | Case Status History, who had the case and when | No | — |

## 4. States

| State | What the user sees | Trigger |
|---|---|---|
| 1. To accept (shown) | how long ago it was given, time left to accept, "Accept case", "Pass to another doctor" | an Urgent case is given to him |
| 2. To answer (shown, top) | the answer box; "Close case" is off; a reminder every `take_within_min` (BR-029) | he accepted, or a nurse passed it on |
| 3. Answered, not opened (shown) | #11; he may close, and is asked to wait | he sent the guidance |
| 4. Opened (shown) | "The mother opened it HH:mm"; "Close case" | she opened the notice or the page of her report, or tapped "Understood" |
| 5. Closed (shown) | who closed it and when; no form | "Close case" |
| View only (shown) | "Nothing to do here"; no answer form | another member of staff has the case |
| Past the time | "This case went to the head nurse"; he can still answer until another doctor gets it (BR-028) | the limit has passed |
| Chatbot case (shown) | #8A | `case_source` = Chatbot |
| Her notifications are off | nothing is said about opening | S-010 |
| Empty / Loading / Error | shared templates (D-27); what he typed is kept | no data / loading / saving fails |

## 5. Interactions and navigation

| # | Element | User action | System response | Goes to screen |
|---|---|---|---|---|
| 1 | "Accept case" | click | the case is his, the next step becomes "Reply to the mother" | stays |
| 2 | "Pass to another doctor" | click | goes to the next doctor step at once (FR-045); the page shows the case as it is now | stays |
| 3 | "Send guidance" | click | saves the Staff Response, notifies the mother, no status change (D-37) | stays |
| 4 | "Close case" | click | Case → Resolved, clears the red flag (D-44), notifies the mother | stays |
| 5 | "Save instruction" | click | saves the Watch-Flag for her latest visit (FR-025, BR-030) | stays |
| 6 | "Continue, edit or stop ›" | click | opens the review of her instructions | `S-107` |
| 7 | A tab on the right | click | shows that part | stays |
| 8 | A case on the left | click | opens it | `S-064D` |

## 6. Screen-level rules

| Rule ID | Rule | Source |
|---|---|---|
| SR-001 | A doctor closes a case only after a doctor has answered in it; what the nurse wrote before does not count. One line that confirms it is enough. | `spec-CLI.md` BR-012, Q43 (1); D-185 |
| SR-002 | "Send guidance" does not change the status; only "Close case" does. | D-37 |
| SR-003 | He writes freely, without templates. The above-threshold guidance of an instruction is set on `S-107`; an instruction edited here keeps the one it has, and with none S-028 uses the hospital's default. | D-24; Q43 (3); D-185 |
| SR-004 | The answer counts as opened when she opened its notice or the page of her report (`S-026`, also from "My reports"), or tapped "Understood". | D-181, Q43 (5); D-185 |
| SR-005 | Every value has a source label; every threshold comes from THRESHOLD_RULE and every number of minutes from RESPONSE_RULE. | D-10; BR-017 |
| SR-006 | For a chatbot case only the conversation of the question passed on is shown. | BR-009; D-78 |
| SR-007 | No Call / Message / SpO2 / "via Bluetooth" / document links / "Risk Level" on this screen. | `spec-CLI.md` §1 Out of scope |

## 7. Linked requirements

| FR ID (from the module spec) | What this screen does for it |
|---|---|
| FR-003, FR-014, FR-015 (`spec-CLI.md`) | The mother's report |
| FR-007, FR-008, FR-010 | Tabs Pregnancy and Measures |
| FR-016, FR-021 | Close case |
| FR-024 | Send guidance to the mother |
| FR-025 | Add an instruction; continue / edit / stop on `S-107` |
| FR-027 | Doctor in charge, "On duty for Dr. …" |
| FR-039, FR-045 | Accept, or pass to another doctor |
| FR-047 | Reminders |

## 8. Responsive and accessibility notes

- Web screen, drawn at 1480 px; checked in the app down to 500 px, where the columns stack.
- Level, status, time left and "opened / not opened" are always written in words.

## 9. Open questions

| # | Question | Blocking? | Status |
|---|---|---|---|
| 1 | Maximum length of the note of an instruction (#14). | No | Open |
| 2 | Is a list of all the mother's cases needed on this screen (FR-009, FR-013)? Built: her other open cases only. | No | Open (`spec-CLI.md` Q13) |
| 3 | A doctor's confirmation of SR-001 and SR-003. | No | Open (`spec-CLI.md` Q43) |

---

## Completion checklist

- [x] The mockup is a separate image file, named with the Screen ID (`img/S-064D.png`).
- [x] Every visible element in the mockup appears in the element inventory.
- [x] Every input element has a validation rule or an explicit `[NEEDS CLARIFICATION]`.
- [x] All states are filled in.
- [x] Every navigation target is a Screen ID that exists in the Screen List.
- [x] Every element that displays data names its source, matching the module spec.
- [ ] Ánh + Chi confirmed the mockup.

## D-175 — instructions follow each visit (built 22/12/2026)

- The "Doctor's instructions" card links to the review ("Continue, edit or stop"), a page of its own that also opens without a case. There, each active instruction shows its visit and date, the mother's newest value and its threshold label, and three choices: **Continue**, **Edit**, **Stop**; "Add another metric" is for another Group 2 metric. The form "Add / edit instruction" stays on S-064D and follows the same rule.
- Stop asks for no written reason. When the newest value is outside the threshold, the doctor must tick a confirmation first; without it nothing is saved and what was typed stays on the page.
- When an instruction is from before her latest visit, the card shows "Instructions to review"; when a routine check-up passed without a new visit, "Past the week N check-up, no new visit" (`spec-CLI.md` BR-030).
- Continue, Edit and Add belong to her latest visit, set by the system. With no choice nothing changes (`spec-CLI.md` BR-030).
- The review is state 2 of `S-107`; it also opens from "Mothers after a visit" (from "My work") for a mother with no case.
- Wireframe (Chi to review): `img/S-064D-review-proposed.png`. Nothing is chosen in advance; one "Save instruction" saves every choice. `img/S-064D.png` shows the page of D-184.

![S-064D, proposed review](img/S-064D-review-proposed.png)

## Proposed D-201 — inviting the mother to a visit (26/12/2026)

In "Gửi hướng dẫn cho mẹ", under the text: "Mời mẹ đến khám" opens day (Hôm nay, Ngày mai, Ngày kia, Sau 3 ngày, Sau 1 tuần, Ngày khác) and time frame (the six of S-105). "Thêm lời mời" keeps the choice ("Sửa", "Bỏ"); it is sent with "Gửi hướng dẫn", with or without a text. Urgent case: the picker is open on "Khám ngay" and says which visit she already has. After sending: "Đã mời mẹ …" with "Mẹ chưa phản hồi" / "Mẹ báo sẽ đến", or "Mẹ chưa đặt" / "Mẹ đã đặt".

## Proposed D-220 — past visits (27/12/2026)

In the tab "Pregnancy": "Summary of n visits" in place of the table "Past visits" when there are at least two visits. Its content is described in `S-107`.
