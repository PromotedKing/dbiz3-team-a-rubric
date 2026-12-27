# Screen Spec: S-104 Onboarding guide

| Field | Value |
|---|---|
| Screen ID | `S-104` (new ID, not in the DBIZ2 Screen List — D-74) |
| Screen name | Onboarding guide |
| Actor | Mother |
| Priority | Must (PRD M1 — D-74) |
| Belongs to module | `spec-ACC.md` |
| Mockup image | `img/S-104.png` (4 pages in one image; screenshots of the built app with sample data, 27/12/2026; Chi to review) |
| Status | Draft (14/10/2026 — PRD alignment) |

> **v1.0.0 app (07/11/2026, D-80 – D-85):** 3 pages (ACC Q20). **Current app: the last section, D-186 (proposed).**

## 1. Purpose

Introduce the main features of Mother & Baby 360 once, right after the mother's first agreement on `S-001` and before pregnancy setup, so that she knows where to find her health data, reports, timeline and chatbot (PRD §2: "An intuitive onboarding guide introduces key features before landing on the dashboard").

**Shown when:** the mother taps "Agree & continue" on `S-001` state 2 for the first time (`spec-ACC.md` FR-028).

**The user leaves this screen when:** she finishes the last page or taps "Skip" (→ `S-007`/`S-046` when there is no due date, otherwise `S-008`), or taps ✕ (`S-083`).

## 2. Mockup

![S-104](img/S-104.png)

The image shows the four pages of D-186 (proposed), not the older inventory in §3.

## 3. Element inventory

| # | Element | Type | Content / data source | Required | Validation |
|---|---|---|---|---|---|
| 1 | Sub-app header: logo + "Mother & Baby 360" | Header | static | No | — |
| 2 | ✕ button | Button | closes the sub-app (D-01) | Yes | — |
| 3 | Guide page: illustration + title + one sentence | Card (carousel page) | static content; proposed pages: Health dashboard (visit results, Doctor's instructions), Report a metric or symptom, Pregnancy timeline & diary, Health chatbot `[NEEDS CLARIFICATION: number of pages and text — spec-ACC.md §10 Q20]` | No | — |
| 4 | Page indicator (dots) | Indicator | current page / number of pages | No | — |
| 5 | "Skip" button (secondary) | Button | ends the guide (FR-028) | Yes | — |
| 6 | "Next" button (primary); on the last page "Get started" | Button | next page; on the last page ends the guide | Yes | — |

## 4. States

| State | What the user sees | Trigger |
|---|---|---|
| Default | first guide page, "Skip" and "Next" | first agreement on `S-001` |
| Last page | "Next" becomes "Get started" | the mother reaches the last page |
| Empty (no data) | not applicable — static content | — |
| Loading | not applicable — static content | — |
| Error | not applicable — no data is loaded or saved `[NEEDS CLARIFICATION: if "guide seen" is stored, a save error is possible — spec-ACC.md §10 Q20]` | — |
| Success / confirmation | none; goes straight to the next screen | "Skip" or "Get started" |

## 5. Interactions and navigation

| # | Element | User action | System response | Goes to screen |
|---|---|---|---|---|
| 1 | "Next" | tap | shows the next page | stays |
| 2 | Guide page | swipe left / right | previous / next page | stays |
| 3 | "Skip" / "Get started" | tap | marks the guide as seen (FR-028) | `S-007`/`S-046` (no due date) or `S-008` |
| 4 | ✕ | tap | asks for confirmation to close the sub-app | `S-083` |

## 6. Screen-level rules

| Rule ID | Rule | Source |
|---|---|---|
| SR-001 | The guide is shown once, after the first agreement and before pregnancy setup; later openings skip it. | `spec-ACC.md` FR-028; D-74 |
| SR-002 | The guide can be skipped at any page. | D-74 |
| SR-003 | The guide contains no medical advice and uses the word "Alert" only for an above-threshold report. | D-22; `spec-ALR.md` BR-010 |

## 7. Linked requirements

| FR ID (from the module spec) | What this screen does for it |
|---|---|
| FR-028 (`spec-ACC.md`, new — D-74) | Shows the guide once, lets the mother skip it |
| FR-003 (`spec-ACC.md`) | Continues to the next screen after the guide |

## 8. Responsive and accessibility notes

- Illustrations need alternative text.
- "Skip" and "Next" stay visible without scrolling on the smallest supported width `[NEEDS CLARIFICATION: width not specified]`.

## 9. Open questions

| # | Question | Blocking? | Status |
|---|---|---|---|
| 1 | Number of pages, their text and images (`spec-ACC.md` §10 Q20). | No | Open |
| 2 | Is "guide seen" kept only on the device, or stored for the mother? (`spec-ACC.md` §10 Q20) | No | Open |
| 3 | Can the mother open the guide again later (for example from `S-103`)? | No | Proposed 22/12/2026: yes, "Show the app tour again" on `S-103` (D-180) |

---

## Completion checklist

- [ ] The mockup is a separate cropped image file, named with the Screen ID. — `S-104.png` shows the four pages of the built app in one image (27/12/2026)
- [x] Every visible element in the mockup appears in the element inventory. — the inventory is the reference until the image exists
- [x] Every input element has a validation rule or an explicit `[NEEDS CLARIFICATION]` (no input fields).
- [x] All states are filled in, or marked `[NEEDS CLARIFICATION]` with a reason.
- [x] Every navigation target is a Screen ID that exists in the Screen List.
- [x] Every element that displays data names the field it displays, matching the module spec.

## Proposed D-138 — four pages (19/12/2026)

spec-ACC BR-008. One page per service: (1) "Mother & Baby 360 is part of your TCI app"; (2) "Never miss a check-up"; (3) "Your diary and your metrics"; (4) "When something feels wrong" (red illustration mark). Counter "n / 4"; Skip, Next and Get started unchanged. Texts in `docs/ui-label-reference.md`.

## Proposed D-162 — refined look and motion (22/12/2026)

- Same four pages, texts, wash and glass sheet. No "1 / 4" text (the dots carry it for screen readers) and no logo row.
- The illustration is larger and floats; two small labels with sample values pop in beside it (page 1 "Blood pressure 118/76", "Fetal heart rate 146"; page 2 "Week 20 check-up", "Reminder the day before"; page 3 "Calm", "Weight 58,2 kg"; page 4 "A nurse sees it", "Call emergency 115"). They are decoration, hidden from screen readers.
- Swipe left for the next page and right for the previous one. All motion stops with "reduce motion".

## Proposed D-180 — three pages with real pieces of the app (22/12/2026)

Replaces the pages of D-138 and the drawings, floating labels and looping motion of D-162. Wash, glass sheet, dots, Skip, Back, swipe unchanged.

| Page | Title | Beside the text |
|---|---|---|
| 1 | "Results and check-ups come to you" | Her latest visit (date, up to 3 values — HEALTH_METRIC_RECORD, VISIT) and her next appointment (TCI app). With neither: "Latest visit results" and "Week 20 check-up", marked "Example" |
| 2 | "Your diary and your metrics" | Five faces, weight and temperature, marked "Example"; "Only you see your mood, unless you share it in Profile." |
| 3 | "When something feels wrong" | You report → a nurse sees it → the answer arrives in your notifications, marked "Example"; "Emergency: call 115" (text, not a button) |

- Her own data and an example are never on the same page.
- The last button is "Enter your due date" when pregnancy setup comes next, otherwise "Get started".
- Also opened by "Show the app tour again" on `S-103`; the Home tour follows.
- The cards rise once when the page opens; nothing moves with "reduce motion".

## Proposed D-186 — four pages, one moving picture (23/12/2026)

Replaces the pages and cards of D-180. Mock-up seen and approved by Hải Anh on 23/12/2026. The picture uses the mother of the Home header (S-008), in the same green and peach gradients; she stays on every page and what is around her changes.

| Page | Title | Picture |
|---|---|---|
| 1 | "Grow with your baby, week by week" | The week counts from 8 to 40 while the baby grows; ultrasound and diary card; "Hi, Mom!" |
| 2 | "Visit results come to the app" | Pulse line, heart, gauge and calendar, no figures |
| 3 | "Something feels wrong? Tell a nurse" + "Emergency: call 115" (red text, not a button) | Her letter goes to a nurse and an answer comes back |
| 4 | "Any question? Ask the chatbot" | A question and a chatbot that is typing |

- The picture is an illustration: no measured value and no data of the mother, so no "Example" mark is needed.
- "Next", "Back", swipe and the arrow keys turn the page in place; each page keeps its address (`?page=n`), so a refresh or the browser's back button works. Without script the links load each page.
- "Skip" is hidden on page 4, where the main button does the same. The last button is unchanged: "Enter your due date" or "Get started".
- Words in the picture stay at 14 px or more on a short phone. With "reduce motion" the picture stands still.
