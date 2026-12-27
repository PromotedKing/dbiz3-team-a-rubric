# Screen Spec: S-048 Pregnancy timeline

| Field | Value |
|---|---|
| Screen ID | `S-048` |
| Screen name | Pregnancy timeline (DBIZ2 name: Pregnancy Timeline (weekly)) |
| Actor | Mother (the father writes "Messages to Baby" on the mother's device) |
| Priority | Must — the "Messages to Baby" area (#14 – #19) is part of the Must item in the latest MVP Scope, **pending Client approval (D-03)** |
| Belongs to module | `spec-TML.md` |
| Mockup image | `img/S-048.png` |
| Status | Draft (revised 14/10/2026 — integrated journey layout, D-75; the drawing is older, the current app is in §2) |

> **v1.0.0 app (07/11/2026, D-80 – D-85):** Week strip, Today card, This week list (Màn 6) with "{n} indicators" on each day; below them the week's visit card and the block "Indicators this week" grouped by day with the source label (D-75); a day opens the day screen (Màn 7) — TML §7.3.
>
> **21/12/2026 (D-146, proposed):** the visit card shows the ultrasound report date under the measurements; on the day screen the baby's values and the mother's values are two groups (TML BR-003).

## 1. Purpose

View each gestational week, top to bottom (D-75): the week's health indicators listed by day, then the actual visit in that week (ultrasound image, measurements from the report, doctor's note — seed data in the MVP, D-59) and the week's diary entries. The mother's and father's "Messages to Baby" are part of the Must item "Pregnancy Timeline & Baby Memory Journal" in the latest MVP Scope, pending Client approval (D-03); if the Client does not approve, #14 – #19 are removed. There is no system-generated weekly reference content (Tips, "Size of") `[PENDING CLIENT: D-02]`.

**Shown when:** the mother taps the gestational week card / "Pregnancy timeline ›" on Home `S-008` (belongs to the Home tab — D-30). Opens on the current week by default `[NEEDS CLARIFICATION: the drawing shows Week 26 while the current week is Week 28 — see §9 Q3]`.

**The user leaves this screen when:** she taps ←, ✕ (`S-083`), "+ Add diary entry" (popup `S-051`), "My journey" (`S-105`), or a tab.

## 2. Mockup

**Older drawing (D-75, 14/10/2026):** the first image below predates this change; where they differ, this spec is the reference. New order: #1 – #6, #6a – #6d (daily indicators), #7 – #13 (visit card), #20 – #22 (diary), #14 – #19 (Messages to Baby), #6e ("My journey"), #23.

![S-048](img/S-048.png)

### As built (28/12/2026)

![S-048, current app](img/app/S-048.jpg)

Screenshot of the app with sample data.

- The baby, the size comparison of the week and the day strip are one card; the comparison is fixed, not a measurement (D-165, D-202, proposed).
- "Photo memories" opens her diary photos as a ring (D-211, D-215, proposed).
- The mood icon stands beside the date of a diary entry (27/12/2026).
- "Messages to Baby" cannot be written yet (D-03, pending Client).

The image above it is the earlier drawing; Ánh and Chi to review this one.

## 3. Element inventory

| # | Element | Type | Content / data source | Required | Validation |
|---|---|---|---|---|---|
| 1 | ← button | Button | navigation | Yes | — |
| 2 | Title "Pregnancy timeline" | Header | static | No | — |
| 3 | ✕ button | Button | close the sub-app (D-01) | Yes | — |
| 4 | "‹ Week 25" button | Button | previous week (`spec-TML.md` FR-002, D-04) | Yes | hidden / disabled on the first week `[NEEDS CLARIFICATION]` |
| 5 | "Week 26" + date range "13/09/2026 – 19/09/2026" | Text | Pregnancy Week Content — Week Info, date range (calculated from the EDD — `spec-ACC.md` Profile) | No | — |
| 6 | "Week 27 ›" button | Button | next week (FR-002) | Yes | maximum week limit `[NEEDS CLARIFICATION]` |
| 6a | Section title "Indicators this week" (not drawn — D-75) | Header (section) | static | No | — |
| 6b | Day heading, e.g. "15/09/2026 (Tue)" (not drawn) | Header (list group) | the day of `measured_at` (`spec-TML.md` FR-012) | No | days without a record are not listed |
| 6c | Indicator row, e.g. "Blood pressure — 132/84 mmHg · From visit", "Weight — 56.5 kg · Self-entered" (not drawn) | List item | Health Metric Record — metric, value, unit, source (`spec-HLT.md` §6) | No | no threshold check added on this screen (`spec-TML.md` BR-008) |
| 6d | Empty state "No indicators this week." (not drawn) | Empty state | when the week has no Health Metric Record (`spec-TML.md` Q17) | — | — |
| 6e | "My journey ›" button (not drawn) | Button | opens `S-105` (`spec-TML.md` FR-013) | No | — |
| 7 | Card "Visit 15/09/2026" + label "From visit" | Card header + Label | Visit — visit_date (`spec-HLT.md` §6, D-42); source label D-10 | No | — |
| 8 | "Ultrasound image" | Image | Visit — ultrasound_image | No | hidden when the visit has no image `[NEEDS CLARIFICATION: spec-TML.md Q10]` |
| 9 | "Fetal length — xx cm" | Text | Visit — fetal_length | No | — |
| 10 | "Estimated weight — xxx g" | Text | Visit — estimated_fetal_weight | No | — |
| 11 | "Measurements per ultrasound report dated 15/09/2026" | Text | Visit — ultrasound_report_date (`spec-TML.md` BR-003) | No | always shown with the measurements |
| 12 | "Doctor's note — [Note content]" | Text (card) | Visit — doctor_note | No | — |
| 13 | Empty state "No visit this week." | Empty state | when the week has no Visit (BR-003, D-04) | — | — |
| 14 | Card "Messages to Baby · Week 26" + label "Family" — Must item, **pending Client approval (D-03)** (applies to #14 – #19) | Card header | Family Message (`spec-TML.md` §6, FR-011) `[PENDING CLIENT: D-03]` | No | — |
| 15 | Message "From Mom · 14/09/2026 — "Baby, Mom had a check-up today and you are doing great!"" | Text (card) | Family Message — author = Mother, created_at, text | No | — |
| 16 | Message "From Dad · 16/09/2026 — "Dad will read you a story every night."" | Text (card) | Family Message — author = Father | No | — |
| 17 | "+ Message from Mom" button | Button | creates a Family Message with author = Mother (FR-011) | No | ≤ 200 characters (BR-004); input form not drawn `[NEEDS CLARIFICATION: spec-TML.md Q8]` |
| 18 | "+ Message from Dad" button | Button | creates a Family Message with author = Father | No | same as #17 |
| 19 | "Each message is limited to 200 characters. Dad writes on Mom's device and does not need a separate account." | Text | static (D-03) | No | — |
| 20 | Title "Diary · Week 26" | Header (section) | static | No | — |
| 21 | Diary entry "18/09/2026 · First time feeling the baby kick" + thumbnail | List item | Diary Entry — entry date, text (truncated), first Diary Image (`spec-TML.md` §6) | No | — |
| 22 | "+ Add diary entry" button | Button | opens popup `S-051` (FR-008) | Yes | — |
| 23 | 5-tab bar, "Home" selected | Toggle (tab) | navigation (D-30) | Yes | — |

## 4. States

| State | What the user sees | Trigger |
|---|---|---|
| Default (drawn) | a week with a visit, messages and diary entries (messages: pending Client approval, D-03) | screen opened / week changed |
| Week with no visit | the visit card is replaced by "No visit this week."; no system-generated measurements (BR-003) | the week has no Visit |
| Week with no indicators | "No indicators this week." (#6d) in place of the daily listing (D-75) | the week has no Health Metric Record |
| Week with no messages / diary entries | `[NEEDS CLARIFICATION: not drawn — hide the card, or show it empty with the button]` | no Family Message / Diary Entry |
| Empty (no data) | as the two rows above | — |
| Loading | shared skeleton (D-27); adjacent weeks already prefetched (FR-004) | week changed |
| Error | shared error component + "Retry" (D-27) | loading the week failed |
| Success / confirmation | after a diary entry is saved: toast "Diary entry saved" (S-053), then back to this screen (FR-010) | save on `S-051` |

## 5. Interactions and navigation

| # | Element | User action | System response | Goes to screen |
|---|---|---|---|---|
| 1 | "‹ Week …" / "Week … ›" | tap | loads the previous / next week (FR-002, FR-003) | stays |
| 2 | "+ Message from Mom" / "+ Message from Dad" | tap | opens the message input `[NEEDS CLARIFICATION: input form not drawn]`; saves a Family Message | stays |
| 3 | Diary entry | tap | no edit or delete (D-60); `[NEEDS CLARIFICATION: whether a detail view opens — not drawn]` | — |
| 4 | "+ Add diary entry" | tap | opens the diary popup (linked to the current week — BR-005) | `S-051` |
| 4a | "My journey ›" (#6e) | tap | opens the journey review by stage (`spec-TML.md` FR-013) | `S-105` |
| 5 | ← | tap | — | `S-008` |
| 6 | ✕ | tap | asks for confirmation to close the sub-app | `S-083` |
| 7 | Tab | tap | — | `S-008` / `S-023` / TCI app / `S-031` / `S-103` |

## 6. Screen-level rules

| Rule ID | Rule | Source |
|---|---|---|
| SR-001 | Week content comes only from actual visits (ultrasound image, measurements from the report with the report date, doctor's note). No system-generated weekly measurements, no Tips, no "Size of". | D-04; D-02 `[PENDING CLIENT: D-02]`; `spec-TML.md` BR-003 |
| SR-002 | Visit data is read-only; the mother cannot create / edit it. | `spec-TML.md` BR-001 |
| SR-003 | Each message ≤ 200 characters; the author is Mother or Father; the father writes on the mother's device and has no account of his own. | D-03 `[PENDING CLIENT: D-03]`; `spec-TML.md` BR-004 |
| SR-004 | A new diary entry is always linked to the current week, even while another week is being viewed. | `spec-TML.md` BR-005 |
| SR-005 | The visit card always carries the source label "From visit". | D-10 |
| SR-006 | Order on the screen: indicators by day and the visit card with the ultrasound image first; diary entries and Messages to Baby below. The view stays weekly (‹ / ›). | D-75 |
| SR-007 | The daily indicator listing shows each value with its source label and never raises an alert. | `spec-TML.md` BR-008; D-11 |

## 7. Linked requirements

| FR ID (from the module spec) | What this screen does for it |
|---|---|
| FR-002 (`spec-TML.md`) | Week navigation with arrows |
| FR-003 | Loads the week's data (daily indicators + Visit + diary entries + messages) |
| FR-004 | Prefetches adjacent weeks |
| FR-005 | The week's visit card |
| FR-012 (new, D-75) | Indicators of the week listed by day (#6a – #6d) |
| FR-013 (new, D-75) | "My journey ›" opens `S-105` |
| FR-006 | Personalization by the mother's gestational week |
| FR-008 | "+ Add diary entry" opens `S-051` |
| FR-011 (new, Must — pending Client approval) | "Messages to Baby" `[PENDING CLIENT: D-03]`; if the Client does not approve D-03: remove #14 – #19, FR-011 and the Family Message entity |
| FR-001, FR-007 | **Won't** — weekly Tips / reference content removed `[PENDING CLIENT: D-02]` |

## 8. Responsive and accessibility notes

- Smallest supported width: `[NEEDS CLARIFICATION: not specified]`.
- The two measurement fields (fetal length, estimated weight) stack vertically on narrow screens; so do the "+ Message from Mom" / "+ Message from Dad" buttons.
- The ultrasound image needs alternative text (e.g. "Ultrasound image, 15/09/2026").

## 9. Open questions

| # | Question | Blocking? | Status |
|---|---|---|---|
| 1 | Does the Client approve removing Tips (D-02) and adding "Messages to Baby" (D-03)? If D-02 is not approved, FR-001 / FR-007 return to Must and the screen must be redrawn; if D-03 is not approved, remove #14 – #19, `spec-TML.md` FR-011 and the Family Message entity. The latest MVP Scope lists "Messages to Baby" in the Must item, pending Client approval. | Yes | Open `[PENDING CLIENT: D-02]` `[PENDING CLIENT: D-03]` |
| 2 | Is a message linked to the week being viewed or to the current week (D-35); can messages be edited / deleted; limit on the number of messages per week; input form (see `spec-TML.md` Q8). | No | Open |
| 3 | Which week does the screen open on by default (the drawing shows Week 26; the current week is Week 28)? | No | Open |
| 4 | How is a week with several visits displayed; how is a visit missing an image / measurements displayed (see `spec-TML.md` Q10)? | No | Open |
| 5 | Where does Visit data come from in the MVP (demo seed data or an entry screen) (see `spec-HLT.md` Q14)? | No | Resolved (D-59): demo seed data, no entry screen |

---

## Completion checklist

- [x] The mockup is a separate cropped image file, named with the Screen ID.
- [x] Every visible element in the mockup appears in the element inventory.
- [x] Every input element has a validation rule or an explicit `[NEEDS CLARIFICATION]` (messages ≤ 200 characters).
- [x] All states are filled in, or marked `[NEEDS CLARIFICATION]` with a reason.
- [x] Every navigation target is a Screen ID that exists in the Screen List.
- [x] Every element that displays data names the field it displays, matching the module spec.
- 21/12/2026 (D-148, proposed): the visit card lists the baby's heart rate, estimated weight and length (#9) on separate lines under "Baby's measurements".


## D-165 — size comparison (22/12/2026)

- Under the stage illustration, weeks 4–40: a glass pill "About the size of {item}" (vi: "Bé to cỡ {item}"), popping in when the week changes. Fixed list in `tml/weeks.py` (source eva.vn, 05/10/2024); not a measurement. Hidden for weeks outside 4–40.
- Revised the same day: a card with the nearest emoji in a round badge, "Tuần này bé to cỡ" over the item name in bold (🌿 where no emoji exists).

## Proposed D-192 — touch the baby (23/12/2026)

The shapes around the illustration drift slowly and the baby floats. The illustration is a button: a touch makes the baby wiggle, sends hearts and shows one of “Con chào mẹ!”, “Con yêu mẹ!”, “Con đang lớn từng ngày!” in turn. Decoration only (SR-001 holds): no health content, nothing stored. With “reduce motion” only the greeting shows.

## Proposed D-193 — the greeting bubble (23/12/2026)

- The bubble sits above the baby, in the middle, with a small tail pointing to the baby.

## Proposed D-202 — new comparison list (26/12/2026)

Weeks 1 – 40, from the "Bump to Baby" picture; replaces the eva.vn list of D-165. An item without an emoji has its own drawing instead of 🌿. Weeks 1 – 3: the card without the illustration.
