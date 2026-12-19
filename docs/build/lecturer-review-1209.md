# Lecturer review of 09/12/2026 — analysis and actions

Source: the team's note "Góp ý của thầy về Mẹ & Bé 360 (buổi ghi âm 09/12/2026) — việc nhóm cần làm" (automatic
transcript of a 25-minute recording). Analysed by Sang on 18/12/2026 against `main` at `1f61901`. The lecturer's main
message: the business analysis is the weakest part — the team assumed instead of meeting users.

Verdict: **reasonable** = we agree and changed something; **partly** = we agree with the aim, not with every detail;
**needs users / SME** = cannot be settled by the team alone. All decisions are *proposed* until the team meeting
(point 9) and, where marked, the hospital confirm them.

| # | Point (summary) | Verdict | What was done | Still open |
|---|---|---|---|---|
| 1 | Drop "one open case for all nurses" | Reasonable — the app let four nurses act on the same case | D-125: "Take case"; a taken case leaves the other nurses' list and is read-only for them (CLI BR-014) | Confirm with nurses (CLI §10 Q28) |
| 2 | Clear assignment: take a case, shift roster, head nurse, ticket model | Reasonable | Chosen: take-a-case + head nurse (user's choice). Only a nurse on shift acts; the head nurse assigns and reassigns (BR-015) | Real roster source (CLI §10 Q22) |
| 3 | Head nurse has no account; clarify roles | Reasonable | `is_head_nurse` in STAFF, seed nurse Hoàng Thị Yến; permission table updated | — |
| 4 | Access off shift / off site / off hospital devices | Reasonable | Off shift = view only (E-6, built). Network, device and hours limits written as a deployment requirement (E-7, not built: the demo is hosted) | Agree with Thu Cuc IT (Q28) |
| 5 | Urgent cases must be pushed, with levels | Reasonable | Levels Urgent / High / Routine; banner on every clinical page; list pages reload every minute (BR-016) | Push outside the web (SMS / Zalo) still CLI §10 Q25 |
| 6 | Learn the hospital's real structure; follow it or prove a better one | Reasonable, **needs users** | Interview kit with the hypotheses each decision rests on: `docs/build/user-research-plan.md` | Interviews not done |
| 7 – 8 | Meet mothers and staff; collect evidence; update the PRD | Reasonable, **needs users** | Same kit: who, questions, note frame without personal data | The team must go |
| 9 | Team meeting to settle the business decisions | Reasonable | D-125 – D-129 are listed as proposed for that meeting | Meeting |
| 10 | Booking: no specialty step from Mẹ & Bé | Reasonable | D-126: place and Obstetrics fixed, "any obstetrician" option (APT BR-004) | — |
| 11 | Small buttons after the reason step | Reasonable | Confirmation screen: large reminder switch, two stacked full-width actions | — |
| 12 | Smarter booking: routine visits by week, screening questions | Partly — the schedule is clinical content | D-129: next routine visit from the WHO 2016 eight-contact model with its source; "How are you this week?" when no weight for 7 days (APT BR-005) | Thu Cuc's own schedule and questions (APT §10 Q12, SME) |
| 13 | Keep reminders and history | Already built | No change | — |
| 14 | Green / red for normal / abnormal | Reasonable | Visit values carry their label colour, with a key (HLT BR-008) | — |
| 15 | Feedback and a next step after entering a value | Reasonable | After "Save metrics": purpose + four next steps; weight change since the previous entry and the visit | — |
| 16 | 87 kg gave no warning | Partly — self-entered weight has no threshold by design (HLT BR-003), and a rule needs week and BMI | The jump is now shown (+x kg); the note says when to report a symptom | Weight-gain rule (HLT §10 Q20, SME) |
| 17 – 19 | Chatbot: more real sources, say which model and its limits | Already handled on 17/12 | D-119 knowledge base with sources, `docs/build/chatbot-model-card.md` | SME review (BOT §10 Q22) |
| 20 | Topic scope, out-of-scope questions | Already specified | BOT BR-005, FR-010; model card §2 | — |
| 21 | Guidance to the mother too thin | Already handled on 17/12 | D-120 drafts for the SME, `docs/build/guidance-templates-draft.md` | SME |
| 22 | UI convention: minimum ~18 px, button size and spacing, status colours | Reasonable | D-128: mother's app body 17 px, nothing under 14 px; clinical web nothing under 13 px; tap targets ≥ 44 px, 8 px apart | Body 18 px if the team prefers (one place) |
| 23 | Review every screen against it, booking and health first | Reasonable | Both screens redone; type scale applies to all screens through the shared CSS | Full visual pass by `screens/` owners (Ánh, Chi) |

## How it was checked

- `PYTHONIOENCODING=utf-8 uv run python -m pytest -q -p no:warnings`: all tests pass except the one known failure
  `tests/integration/test_acc_profile_pages.py::test_profile_page` (pre-existing on `main`).
- New tests: `tests/unit/test_cli_claim.py` (14), `tests/integration/test_lecturer_review_1209.py` (10).
- `python data/seed/generate_seed.py` (OK, 156 rows), `python tools/check_data_model.py` (OK, 180 columns, 41 relationships).
- Looked at in a browser on a local run: nurse list with the banner, head nurse case page, booking and confirmation,
  health page after entering 87 kg.
