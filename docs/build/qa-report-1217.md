# QA report of 17/12/2026: triage and fixes

The QA report "Báo cáo QA Mẹ & Bé 360 v1.0.0" (17/12/2026) tested the hosted demo and a private copy built from commit
`449aab4`. Its verdict is **no-go for real patients** (34 findings, 19 of severity S1); it accepts internal demos with
invented data. The report itself is not in the repository.

Every finding that could be checked in the code was confirmed (BOT owner Sang, 17/12/2026). The table below shows:

- **Fixed (D-121)**: changed on branch `sang/qa-fixes`, with a test that reproduces the finding (`tests/integration/test_qa_report_1217.py`, unless another test is named).
- **Spec first**: the code follows the spec, or the fix changes behaviour the team has not decided. The owner of the spec decides first.
- **SME / hospital**: needs a clinician, the hospital or a lawyer. The app must not guess a threshold or clinical text (AGENTS.md rule 7).
- **Infrastructure**: a known limit of the free hosting (`adr-hosting.md`).

## Fixed in D-121 (proposed)

| ID | Finding | Fix |
|---|---|---|
| BUG-29 | A doctor who does not look after the mother could still close her case or write guidance and instructions by POST | BR-010 is checked before every staff action that writes (`cli/routes.py` `in_care`); the doctor the case is assigned to may always finish it |
| BUG-32 | On the hosted app anyone could open another mother's sub-app by typing her TCI account code, and overwrite her name and phone | The simulated TCI app signs the identity it posts (`webguard.py`). An unsigned identity, from the "Simulate another TCI account" tool, needs the team password on the hosted app |
| BUG-20 | No check of the sending site; no security headers | A POST whose `Origin` (or `Referer`) is another host gets 403. Every response sets `X-Frame-Options`, `X-Content-Type-Options`, a `frame-ancestors` CSP and `Referrer-Policy`. Pages under `/m/` and `/staff` are `no-store`, and the hosted app adds HSTS |
| BUG-05 | The chatbot took "ra huyết hồng" and "bụng gò cứng từng cơn" as off topic; "nước chảy ra ướt hết quần", blurred vision with a swollen face, high fever and breathlessness were not danger signs | The danger-phrase list is widened on the safe side (`keywords.json`, `danger_phrases_note`). "Em vừa bị sảy thai" now gets the nurse offer instead of a model answer. The list stays Pending SME (BOT §10 Q2) |
| BUG-06 | "Em bị vỡ ối" sent twice: the second message vanished without a reply (D-90, 5 minutes) | A question that needs a nurse is never dropped: asked again, it gets the card again. Only the same minute counts as a double send for other questions. One case per question still holds (`test_bot_chat.py`, `test_two_devices.py`) |
| BUG-03 | "Latest" on S-027 was the latest sent, so an old normal reading hid today's high one | Ordered by the measured time |
| BUG-31 | Glucose accepted "inf", "nan", "1e3" and "-5"; "inf" then crashed the history page | Every metric accepts only plain decimals greater than 0; blood pressure 0 is refused |
| BUG-21 | Glucose refused "5,3" while weight accepted "58,4" | Glucose accepts a decimal comma and stores "5.3" |
| BUG-22 | The same report sent twice made two reports and two cases | The same report again within 10 minutes opens the first one |
| BUG-07 (display) | S-028 showed the English seed title "Default above-threshold guidance" as the guidance | A title-only template is not shown. S-028 says that the hospital has not provided the written guidance yet, that a nurse will review the report, and to call the hotline if she feels unwell (`test_metric_alert.py`). The clinical text itself is D-120 / ALR §10 Q24 |
| BUG-23 | Lists of several symptoms stayed English ("Absence/fetal movement, …"); the English page title was "App name" | A list of known labels is translated item by item, before the "{a} of {b}" pattern could match. The title uses the app name |
| BUG-17 | "Hủy lịch" cancelled at once | A confirmation step with the date and time; the server refuses a cancel without it (`test_tci_booking.py`) |
| BUG-26 | A booking error opened a separate error page | The message is shown at its field, and what she typed is kept |
| BUG-27 | Tiles of the simulated TCI app opened nothing | Marked "Sắp có" and greyed out |

## Spec first (owner decides)

| ID | Finding | Owner | Note |
|---|---|---|---|
| BUG-01 | After a danger symptom, S-026 says only "if it gets worse, go to the hospital" | ALR (Tâm) | A full-screen "go to emergency now" also needs the hotline (BUG-02) and the SME's list (BUG-13). Keep "Alert" for S-028 only (ALR BR-010) |
| BUG-04 | Home shows the visit's blood pressure as "Normal" while a newer report is above threshold | HLT (Ánh) | HLT shows visit data by design; showing reported values on Home is a spec change |
| BUG-10 | A pregnancy past the due date cannot be set up | ACC (Chi) | ACC US scenario 3 refuses a due date in the past. The error text also names the wrong reason |
| BUG-11 | An earlier visit set in the doctor's reply does not appear in Appointments or on Home | APT / CLI | Appointments come from the TCI app (D-88) |
| BUG-12 | A sample doctor reply contradicts itself | Seed (Hải Anh) | Via `generate_seed.py`, never by hand |
| BUG-16 | Her own reports fill the notification list and push the doctor's reply down | ACC / ALR | |
| BUG-18 | Overlapping appointments (10:00 and 10:07) | APT | Slot length is not specified |
| BUG-25 | A green tick next to "Not viewed" | ALR / UX | The status wording and an expected response time need a decision (CLI response time) |
| BUG-30 | The nurse queue does not put danger symptoms and chatbot danger flags first | CLI (Trung) | The dashboard already groups "Alarm symptoms"; the queue order is CLI BR |
| BUG-34 | An escalated case can reach no doctor; no automatic escalation over time | CLI (Trung) | Needs an on-call rule and a response deadline |
| BUG-24 | Contrast below WCAG AA and small tap areas | UI (Ánh, Chi) | Colour change across the theme |

## SME / hospital / legal

| ID | Finding | Who |
|---|---|---|
| BUG-02 | The call button shows "1900 xxxx" | Hospital: real hotline (BOT §10 Q8). Consider 115 |
| BUG-07 (text) | No approved guidance text | SME: D-120 drafts, ALR §10 Q24 |
| BUG-08 | No "severe" level (for example from 160/110, or from 140/90 with severe symptoms) | SME, then a THRESHOLD_RULE row. Never a number in code |
| BUG-09 | Upper thresholds only; no rule for temperature or heart rate | SME, THRESHOLD_RULE |
| BUG-13 | The symptom list lacks fewer movements, early contractions, fever, fits, breathlessness, heavy swelling, epigastric pain | SME (D-73) |
| BUG-14, BUG-15 | Impossible values (1200/80, 584 kg) and very old dates are accepted | SME: valid ranges (ALR §10 Q9, D-16) |
| BUG-19 | Consent: no links, no mention that chat text goes to an AI service, no withdraw, export or delete | Legal (Law 91/2025/QH15), ACC |
| BUG-33 | A nurse may close an alarm-symptom case without a doctor, and any case may close without a reply to the mother | SME: which symptoms must go to a doctor (CLI BR-012) |
| Chatbot | The wording after a miscarriage; the leg-cramp answer of the live model | SME; the knowledge base has no leg-cramp entry (D-119) |

## Infrastructure

| ID | Finding | Note |
|---|---|---|
| BUG-28 | Reports vanish when the free server sleeps or restarts | By design for a demo with invented data (`adr-hosting.md`). Real use needs a persistent disk and a plan that does not sleep |

## Not tested by QA

The QA report did not test these:

- a real phone;
- push notifications;
- a screen reader;
- loss of network;
- load;
- diary photo upload;
- the chatbot with a live model.

TC-01 – TC-20 in the report are a good base for the next test round.
