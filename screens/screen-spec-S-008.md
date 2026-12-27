# Screen Spec: S-008 Home

| Field | Value |
|---|---|
| Screen ID | `S-008` |
| Screen name | Home |
| Actor | Mother |
| Priority | Must |
| Belongs to module | `spec-ACC.md` |
| Mockup image | `img/S-008.png` |
| Status | Draft (revised 14/10/2026 — week widget opens S-048 (D-75), appointment section Could (D-77); the drawing is older, the current app is in §2) |

> **v1.0.0 app (07/11/2026, D-80 – D-85):** Header "Mẹ & Bé 360" + ✕ (S-083); week card; next-appointment card from the TCI host (spec-APT §7.3); report button; "Mẹ có n thông báo mới" card; "Chỉ số của mẹ ›" (opens S-023) and 4 tiles with › (blood pressure, blood glucose, fetal heart rate with threshold labels; weight); "+ Nhập chỉ số tự theo dõi"; diary card. Tab bar Home · Thai kỳ · Chatbot · Thông báo · Hồ sơ (D-80). No menu rows.

## 1. Purpose

**Shown when:** the mother opens the sub-app from the "Mother & Baby 360" tile (every launch after the first — `S-001`), after she agrees on `S-001` state 2 and a due date already exists, after pregnancy setup on `S-007`/`S-046`, or when she taps the "Home" tab on any screen. There is no ← button (D-27: only Home and the first-time setup screen have no ←).

**The user leaves this screen when:** she taps "Pregnancy timeline ›" (`S-048`), the visit-result notification card, the "My reports" card (`S-029`), the "Doctor's instructions" card (`S-027`), "Health metrics ›" (`S-023`), another tab, or ✕ (`S-083`).

## 2. Mockup

![S-008](img/S-008.png)

### As built (28/12/2026)

![S-008, current app](img/app/S-008.jpg)

Screenshot of the app with sample data.

- Tabs on screen: "Trang chủ", "Thai kỳ", "Chatbot", "Thông báo", "Hồ sơ" (labels Home, Timeline, Chatbot, From doctor, Profile). The header has no "Notifications" button any more: it is the fourth tab.
- Mood and "Write today's diary" come first; then the visit card, the report button, the baby's measurements and the mother's.
- The visit card holds the visit the doctor asked for and the one she booked (D-189, D-190, D-201, D-214, proposed).
- "Listen" on the baby plays a simulated heartbeat at the rate of the last visit; it is decoration, not monitoring (D-218, proposed).
- A report above the threshold is a red card (D-166); an answer of clinical staff opens by itself (D-210, proposed). Neither is in the image.

The image above it is the earlier drawing; Ánh and Chi to review this one.

## 3. Element inventory

| # | Element | Type | Content / data source | Required | Validation |
|---|---|---|---|---|---|
| 1 | Logo + "Mother & Baby 360" | Header | static | No | — |
| 2 | "Notifications" button (header) | Button | opens `S-009` Notification Center (D-39) | No | — |
| 3 | ✕ button | Button | closes the sub-app (D-01) | Yes | — |
| 4 | "Hello, Lan!" | Text | Profile — Name (`spec-ACC.md` `FR-017`) | No | — |
| 5 | Gestational-week card (timeline widget, D-75): "Week 28" + "Due date: 20/12/2026"; tapping the card opens `S-048` | Text | Profile — EDD (`FR-017`); gestational week calculated from the due date entered on `S-007`/`S-046`; format `dd/mm/yyyy` (D-27) | No | — |
| 6 | "Pregnancy timeline ›" link | Text (link) | navigation (D-30) | No | — |
| 7 | Notification card: label "Notification" + "New visit results from 15/09/2026" + › | Text / Button | update notification when new visit results are available — `spec-ALR.md` BR-003; Health Metric Record `source` = From visit (D-10). **No threshold assessment** (wireframe annotation) | No | — |
| 8 | "My reports" card (highlighted): number of reports being handled (e.g. "2 reports being handled" — the 2 "Not viewed" reports on `S-029`) + status label of the latest report / case (e.g. "Not viewed") + › | Button (card) | aggregated from Case (status ≠ Resolved) and the latest Case status (`spec-ALR.md` `FR-002`); report statuses D-18. Replaces the former "Risk assessment" card (ALR-01, HLT-02) | No | — |
| 9 | "Doctor's instructions" card: "Blood pressure, Blood glucose" + › (highlighted) | Button (card) | Watch-Flag (`spec-HLT.md` §6) — list of group-2 metrics assigned by the doctor (D-11); *(D-175)* a metric the doctor stopped leaves the card | No | — |
| 10 | "Self-tracked metrics" section heading | Header (section) | static; terminology D-27 | No | — |
| 11 | "Health metrics ›" link | Text (link) | navigation | No | — |
| 12 | "Weight" card — "57.0 kg" — "27/09/2026 · 07:30" | Text (card) | group-1 Health Metric Record, `source` = Self-entered (D-10, D-11); latest value + `measured_at`; `spec-HLT.md` `FR-005` | No | — |
| 13 | "Temperature" card — "36.8 °C" — "27/09/2026 · 07:30" | Text (card) | as #12 | No | — |
| 14 | "Heart rate" card — "82 bpm" — "27/09/2026 · 07:30" | Text (card) | as #12 | No | — |
| 15 | "Sleep" card — "7 h 30 min" — "27/09/2026 · 06:00" | Text (card) | as #12; duration calculated from the Bedtime / Wake-up time entered on `S-024` | No | — |
| 16 | "Upcoming appointments" section heading — **Could (D-77)**, hidden if APT is not built | Header (section) | static | No | — |
| 17 | Appointment card: "Routine antenatal check-up" — "02/10/2026 · 09:00" — "Thu Cuc Hospital · Dr. Nguyễn Văn A" | Text (card) | Appointment Record (`spec-APT.md` §6; the master record is in the TCI app — APT BR-002); `FR-005` (APT) — **Could (D-77)**, read from the TCI app | No | — |
| 18 | Historical booking CTA — not present in the current app | Not rendered | Booking belongs to the TCI host; no Home button, including when no appointment exists (D-80 / D-86) | No | — |
| 19 | 5-tab bar: Home (selected) · Timeline · Chatbot · From doctor · Profile | Toggle (tab) | D-80; no Appointments tab | Yes | — |

Note: the wireframe's booking CTA and appointment empty-state annotation are historical, superseded by D-80 / D-86. The current app omits the appointment card when no visit exists and shows no booking CTA.

## 4. States

| State | What the user sees | Trigger |
|---|---|---|
| First Home visit | A short hint above the “Report metric / symptom” button explains that the mother can submit a metric or report a symptom there. “Got it” dismisses the hint and returns keyboard focus to the report button. | First opening of Home after onboarding. Dismissal is stored per mother in the current browser or WebView. |
| Default | all sections as drawn: gestational week, new visit-result notification, 2 highlighted cards, 4 self-tracked metric cards, upcoming appointment (read-only; no booking CTA) | screen opens with data |
| Empty (no data) | **Appointments (current app):** read-only S-106 entry row, no booking CTA (proposed D-88). **Other sections (not drawn):** use the same D-27 empty template (icon + 1 sentence + CTA if needed); the notification card is hidden when there are no new results; the exact wording for the "My reports" card, the "Doctor's instructions" card and the self-tracked metrics section is `[NEEDS CLARIFICATION]` — see §9 Q2 | new mother, no data yet in the section concerned |
| Loading | shared skeleton: grey blocks in place of content, same layout (D-27) | screen opening, data loading |
| Error | shared banner "⚠ Could not load data. Retry" (D-27); tapping "Retry" reloads | data load fails |
| Success / confirmation | not applicable — destination screen with no action that needs confirmation | — |
| "My reports" card when there is no report to view | `[NEEDS CLARIFICATION: card content when there are 0 reports being handled — not drawn]` | no open Case |

## 5. Interactions and navigation

| # | Element | User action | System response | Goes to screen |
|---|---|---|---|---|
| 1 | "Notifications" (header) | tap | opens the notification list | `S-009` (D-39) |
| 2 | ✕ | tap | asks for confirmation to close the sub-app (D-01) | `S-083` |
| 3 | "Pregnancy timeline ›" or the gestational-week card (#5) | tap | — | `S-048` (Home tab, D-30; widget D-75) |
| 4 | "New visit results…" card | tap | — | `S-023` ("Latest visit results" section) — inferred; the wireframe does not state the target `[NEEDS CLARIFICATION]` |
| 5 | "My reports" card | tap | — | `S-029` "My reports" (D-26 as revised) |
| 6 | "Doctor's instructions" card | tap | — | `S-027` |
| 7 | "Health metrics ›" | tap | — | `S-023` |
| 8 | Self-tracked metric cards (#12–#15) | tap | `[NEEDS CLARIFICATION: the wireframe does not state whether the cards are tappable]` | — |
| 9 | Historical "Book a visit ↗" control | — | Not rendered in the current app (D-80 / D-86) | — |
| 10 | "From doctor" tab | tap | opens the notification list | `S-009` |
| 11 | "Timeline" tab | tap | opens the pregnancy timeline (D-80) | `S-048` |
| 12 | "Chatbot" tab | tap | — | `S-031` |
| 13 | "Profile" tab | tap | — | `S-103` |

## 6. Screen-level rules

| Rule ID | Rule | Source |
|---|---|---|
| SR-001 | The new visit-result notification is a routine update notification, carries no threshold assessment, and must not be presented as an "Alert". | `spec-ALR.md` BR-003; D-22; wireframe annotation |
| SR-002 | The "My reports" card leads to `S-029` "My reports"; the number of reports being handled and the latest status come from ALR and are not recalculated on this screen. Only the shared status set is used. No risk summary is shown (ALR-01). | D-26 as revised, D-18; ALR-01 |
| SR-003 | The "Self-tracked metrics" section contains only group-1 metrics (weight, temperature, heart rate, sleep) with no threshold label; each card shows the measured time `dd/mm/yyyy · HH:mm`. | D-11, D-27 |
| SR-004 | Home has no booking CTA. Booking belongs to the TCI host; S-012 – S-022 remain reference only. | D-80 / D-86; `spec-APT.md` BR-001 |
| SR-005 | Header: no ←; ✕ → S-083. Root tab bar: Home (selected) · Timeline · Chatbot · From doctor · Profile. No Appointments tab. | D-80 / D-86 |
| SR-006 | No overall "Normal" banner. | No basis in the module specs |
| SR-007 | The appointment section (read-only card) is a Could element (APT); no booking button is included; if APT is not built it is hidden and the rest of the screen is unchanged. | D-77 |

## 7. Linked requirements

| FR ID (from the module spec) | What this screen does for it |
|---|---|
| FR-016 (`spec-ACC.md`) | This is the personalized dashboard loaded after entering the sub-app |
| FR-017 (`spec-ACC.md`) | Shows the mother's name, due date / gestational week |
| FR-005 (`spec-HLT.md`) | Shows the self-tracked metric cards (group 1) |
| FR-002 (`spec-ALR.md`) | Summarizes the mother's report list on the "My reports" card |
| BR-003 (`spec-ALR.md`) | New visit-result notification card, kept separate from Alerts |
| FR-005 (`spec-APT.md`) | Shows the upcoming appointment |
| BR-001 (`spec-APT.md`) | Booking stays in TCI; no booking control on Home (D-80 / D-86) |

## 8. Responsive and accessibility notes

- Smallest supported width: `[NEEDS CLARIFICATION: not specified]`.
- The 2-by-2 grid of metric cards may stack into 1 column on a narrow screen `[NEEDS CLARIFICATION]`.
- Text that must remain readable: metric values and measured times, the "Not viewed" label. Status labels must not rely on colour alone (D-27: colour only supplements the text).

## 9. Open questions

| # | Question | Blocking? | Status |
|---|---|---|---|
| 2 | [NEEDS CLARIFICATION: The empty-state wording for the "My reports" card, the "Doctor's instructions" card and the "Self-tracked metrics" section is not drawn.] | No | Open |
| 3 | [NEEDS CLARIFICATION: Which screen does the "New visit results" card lead to? D-39 does not state it; the inferred target is `S-023` (§5 #4; the same notification type on `S-009` opens `S-023`).] | No | Open |
| 4 | Historical Appointments tab target. **Superseded:** the root bar uses Timeline → S-048; no Home booking CTA (D-80 / D-86, confirmed by Hải Anh on 11/11/2026). | No | Superseded |

---

## Appointment demo fixture (Part A, 11/11/2026)

Demo-only test cases from the generator: `tci-000133` opens Home with a host appointment at 09:00 on initial demo setup day + 1 ("Còn 1 ngày"); `tci-000134` has no host appointment and Home omits the appointment card, as the current UI does. Dates come from the simulated TCI feed, not an MB360 appointment table. Part B is cancelled: no new empty-card CTA or booking button will be added (D-86). See `docs/build/appointment-part-a.md` for limitations and tests. This note does not resolve product questions.

## Completion checklist

- [x] The mockup is a separate cropped image file, named with the Screen ID.
- [x] Every visible element in the mockup appears in the element inventory.
- [x] Every input element has a validation rule or an explicit "none" — the screen has no input fields.
- [x] All five states are filled in, or marked "not applicable"/`[NEEDS CLARIFICATION]` with a reason.
- [x] Every navigation target is a Screen ID that exists in the Screen List, the TCI app, or is tagged `[NEEDS CLARIFICATION]`.
- [x] Every element that displays data names the field it displays, matching the module spec.


## Proposed D-88

The next-appointment card or no-upcoming-appointment row opens the read-only S-106 list. Home has no booking CTA.

### Due-date card layout — 18/11/2026

Use a taller card that reaches both edges and begins directly below the header when there is no toast. Round the bottom corners and use a mint gradient with subtle translucent SVG facets. Place the greeting, due date and pregnancy progress inside the card and span the progress bar across the content width. The card opens S-048.

Blend the app’s dark green accent across the bottom edge and fade it upward into mint while keeping the area behind text light.

Give the greeting and due date visual prominence, align the remaining-days count with the date’s numeric baseline when space permits, and group the pregnancy week and trimester below the progress bar.

Position the greeting slightly above the date block and let it enter with a short fade and upward motion when reduced motion is off.


## Proposed D-177 — empty appointment card

When no upcoming appointment exists, show the existing card surface with a calendar icon, “Chưa có lịch khám sắp tới”, latest VISIT date and calculated week or “Mẹ chưa có lần khám nào. Lịch và lịch sử khám sẽ hiện ở đây.”. Add the full-width green outline handoff “Đặt lịch khám ↗” with accessible label “Đặt lịch khám, mở ứng dụng TCI”, and the small link “Xem lịch khám ›” to S-106. Expired and cancelled appointments are treated as no upcoming appointment.

Hải Anh selected preserving the populated card height and allowing a taller empty card. Both use the existing card radius, shadow and spacing. The populated card has no booking button. This proposal supersedes the earlier no-Home-booking description only for the empty state.

## Proposed D-129 — routine visit and weekly check (18/12/2026)

Lecturer review of 09/12/2026; spec-APT BR-005.
- Card **"Routine pregnancy check-up"**: "Week {n} check-up · in {n} weeks", its source (WHO 2016 model, placeholder until the hospital's schedule), "Book this check-up". Hidden when the next appointment already reaches that week or after the due date. *(D-160, proposed:)* a contact she already had is skipped; before her first visit the card reads "First check-up: as early as possible, by week 12".
- **How are you feeling today?** offers the five diary moods. The selection prefills S-051 for this mother and day in the same tab. She can change or clear it before saving. “Something feels wrong: report a symptom” opens the symptom form.

## Proposed D-135 – D-137 — mother feedback (19/12/2026)

Lecturer review of 09/12/2026, mother side; spec-ALR BR-018, spec-TML BR-009.
- Under the week card: a level 2 report adds a red ! and status to the single notification tile linking to S-009, even with zero or one unread notice; a severe value or an alarm symptom shows the red emergency block with "Call emergency 115" first (level 3). Home opens the block expanded. Collapsing leaves the red warning label and Expand control visible. Expanding restores the urgent title, description and both call actions. The block disappears when the case is Resolved.
- "+ Enter self-tracked metrics" becomes "+ Diary and today's metrics" (S-051); the weight tile opens the weight history, or the diary when no weight exists.

## Proposed D-139 – D-140 — demo review (19/12/2026)

- **D-139:** the level 3 block also shows for an open Chatbot case whose question has the danger flag; text "You told the chatbot about signs that need a medical check. A nurse has your message.", "View status" opens her chat.
- **D-140:** one diary card replaces the "+ Diary and today's metrics" button and the "No diary entry today yet" card; title "No diary entry today yet" or, once written today, "Diary and today's metrics"; subtitle "A feeling, a photo of your bump, your weight or temperature".

Integration decision (20/12/2026): retain the home diary actions from 1146344 instead of the proposed D-140 consolidation. Show the diary and metrics button and, when no entry exists today, the empty diary card.

## Proposed D-145 — demo review (21/12/2026)

- The days-left tag of "Next appointment" is red for today and tomorrow, green from 2 days.
- One diary card (D-140), restored after the merge of 20/12/2026.
- A group 2 metric that the latest visit did not measure shows her last report, with its own source and time.
- Metric cards: a thin line with the threshold value from THRESHOLD_RULE, only the latest point marked (red when above); one reading has no chart; fetal heart rate is placed in its reference range.
- 21/12/2026 (D-148, proposed): the fetal heart rate, estimated weight and length of the baby form a "Baby's measurements" block above "My metrics", with the date of the visit or ultrasound report.

### Home metric navigation update (21/12/2026, proposed for review)

This supersedes the shared selector and Home tile destinations above (S-008, S-025, HLT FR-009). Each Home tile opens only that metric's history with date filters. The baby title opens the latest visit day directly, or the empty baby history without visits. Baby history shows visits newest first with their own measurements and links to the day. The mother title opens S-023 directly in mother-only mode, including after refresh. Baby includes visit-only fetal heart rate, estimated fetal weight (g) and fetal length (cm) by ultrasound report date from VISIT. Mother includes the remaining S-025 metrics. Each history selector stays within its group. Include the latest dated scan in the initial ultrasound range. No new stored fields or thresholds.


## Proposed D-163 — Home easier to read (22/12/2026)

- Under the greeting: "{n} days until you meet your baby".
- A visit asked for earlier is a row at the top of the appointment card (date, who asked, "Not booked yet", "Book this visit"); no separate card.
- Mood card: the button under the faces is "Write today's diary" (opens with the chosen mood). The symptom button moved out; symptoms are reported from the "Report metric / symptom" card.
- Notification card only for an open above-threshold report (unchanged). Any other new notice slides in once at the top for a few seconds and the Notifications tab badge pulses. The emergency card is unchanged.
- Fetal heart rate tile: beating heart icon and a moving trace, decoration only; the value and date stay those of the visit.

- 22/12/2026 (mockup v4 option D): a decorative mother-waiting scene sits to the right of the greeting and countdown; it carries no data.

## Proposed D-180 — Home tour in three steps (22/12/2026)

FR-030. "Report metric / symptom", the Chatbot tab, the From doctor tab. Each step says what it is for and, in two or three lines, how to use it. "Step n of 3"; no progress bar. The part of Home it talks about is scrolled to the top so that the card never covers it.

## Proposed D-188 — app tour in eight steps (23/12/2026)

FR-030. Replaces the three steps of D-180. Each card: when she needs it (chip), what she does (title), how (one or two sentences), dots for the place in the tour, "Back", "Next", "Skip".

| Step | Tab | Lit | When | What |
|---|---|---|---|---|
| 1 | Home | mood and diary card | Every day | Write a diary for your baby |
| 2 | Home | visit card | When you need a check-up | See and book your visits |
| 3 | Home | report card | When something feels wrong | Tell a nurse (red line: 115 first in an emergency) |
| 4 | Home | first box of the baby's values | After each visit | See your baby's values and yours |
| 5 | Timeline | baby picture of the week | Every week | See how your baby grows |
| 6 | Chatbot | question box | When you have a question | Ask the chatbot |
| 7 | From doctor | newest notification, or "You have no notifications." | When you see a red number | Read what your doctor and nurse sent |
| 8 | Profile | guide and album buttons | When you forget how | Open Profile |

Last card, on Home: "Just remember 4 things" (diary, nurse, chatbot, 115) and "Start using the app"; "Skip" and Escape also lead here. From step 5 the tab itself is lit too. A part longer than the screen is lit from its top. The notice pop-up comes after the tour.

## Proposed D-189 — one visit card (23/12/2026)

| Case | Card | Button | Row under it |
|---|---|---|---|
| No appointment | Mint, “Gợi ý”: the routine visit of her week and its source, or “Chưa có lịch khám sắp tới” | Đặt lịch khám | Tất cả lịch khám |
| The doctor asked for a visit, not booked | Peach, “Chưa đặt”: date · time | Đặt lịch khám này | Lịch mẹ đã đặt + date, or Tất cả lịch khám |
| Booked appointment | Mint; mint to peach when it is today or tomorrow; days left, date · time, doctor | Xem chi tiết (S-106 detail) | Tất cả lịch khám, or the routine visit that comes before it |

This replaces the look of D-177, D-129 and D-181 for this card; what is shown and when stays as in BR-005 and FR-016 (spec-APT).

## Proposed D-190 — the visit a doctor asked for (23/12/2026)

One card, two parts. Peach: “Bác sĩ hẹn khám sớm”, “Chưa đặt”, date · time, buttons “Không đặt” and “Đặt lịch này”. Mint, under it: “Lịch mẹ đã đặt”, date · time, “Còn n ngày”; it opens the S-106 detail. “Không đặt” opens a dialog (“Quay lại” / “Không đặt”); after it Home shows the booked-visit card. When the asked visit goes away by itself: BR-005 (spec-APT).

## Proposed D-192 — red block, diary, faces (23/12/2026)

- “Xem trạng thái” is the last line inside the red block and stays when the block is collapsed.
- The diary card at the bottom (D-140) is removed; “Viết nhật ký hôm nay” in the mood card is the one way into S-051.
- Each mood face moves in its own way; after a choice only the chosen one moves. Nothing moves with “reduce motion”.

## Proposed D-193 — warmer Home (23/12/2026)

- Countdown: “Còn {n} ngày nữa mẹ được ôm con rồi!”, 17 px, the number at 24 px; on the due date “Hôm nay là ngày dự sinh, mẹ sắp được gặp con rồi!”; hidden after it.
- With no booked visit, the suggestion card is an invitation: the week, one sentence, the baby picture of the week (weeks 4 – 40), the source (WHO), one full button “Đặt lịch khám”, then “Tất cả lịch khám”.
- “Không đặt” holds only for the demo data it was tapped on.

## Proposed D-195 — the baby's values (23/12/2026)

- One card “Chỉ số của con”: heart rate, a bar with the reference range from THRESHOLD_RULE (display only, no label), the baby picture of the week, estimated weight with the change since the earlier scan, length, “Theo lần khám {date}”. Each value opens its history. With no value yet: “Chưa đánh giá”.
- The mother's tiles and charts are unchanged.

## Proposed D-196 — moving values (23/12/2026)

- Each metric tile and the baby's card move once, when scrolled into view: the number counts up (under 1 s), the chart draws itself, then only the icon and the last point move. Off with reduced motion.

## Proposed D-201 — the doctor's words, and "come in now" (26/12/2026)

The peach card of D-190 also shows the doctor's message. Red card for an Urgent case: "Bác sĩ mời mẹ đến khám ngay", "Đến Bệnh viện Thu Cúc lúc này", the doctor's words, "Gọi bệnh viện" and "Mẹ sẽ đến"; then "✓ Đã báo bác sĩ là mẹ sẽ đến." and "Xem hướng dẫn". Her booked visit stays under it. With two booked visits, the card of the next one says that the later one is still in S-106.
