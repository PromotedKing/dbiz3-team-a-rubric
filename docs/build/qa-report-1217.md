# QA report of 17/12/2026: triage and fixes

The QA report "Báo cáo QA Mẹ & Bé 360 v1.0.0" (17/12/2026) tested the hosted demo and a private copy built from commit
`449aab4`. Its verdict is **no-go for real patients** (34 findings, 19 of severity S1); it accepts internal demos with
invented data. The report itself is not in the repository.

Every finding that could be checked in the code was confirmed (BOT owner Sang, 17/12/2026). The table below shows:

- **Fixed (D-121)**: changed on branch `sang/qa-fixes`, with a test that reproduces the finding (`tests/integration/test_qa_report_1217.py`, unless another test is named).
- **Fixed with a spec change (D-122)**: the code followed the spec, so the spec was changed first (proposed, each owner to review), on branch `sang/qa-group-b`, with a test (`tests/integration/test_qa_report_group_b.py`, unless another test is named).
- **Set from published sources (D-123)**: thresholds, ranges and symptoms taken from ACOG, NICE, ADA, CDC, WHO, RCOG and MEOWS, on branch `sang/qa-group-c`, with a test (`tests/integration/test_qa_report_group_c.py`). Every new THRESHOLD_RULE row is stored **Pending SME** with its source: a Thu Cuc obstetrician confirms or replaces each one before real use.
- **SME / hospital**: needs a clinician, the hospital or a lawyer. The app must not guess clinical text (AGENTS.md rule 7).
- **Infrastructure**: a known limit of the free hosting (`adr-hosting.md`), eased in D-124 on branch `sang/qa-group-d`.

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

## Fixed with a spec change in D-122 (proposed)

| ID | Finding | Fix | Spec, owner to review |
|---|---|---|---|
| BUG-30 | The nurse queue did not put danger symptoms and chatbot danger flags first | "Priority": alarm symptoms and the chatbot's danger flag on an open case first, then above threshold and not viewed, then the rest; each group by longest wait | CLI §7.3, S-061 SR-006 (Trung) |
| BUG-34 | An escalated case could reach no doctor; no escalation over time | A mother without a responsible doctor goes to the doctor on duty. A case whose doctor is later Away, or that no doctor answers within 30 minutes (ALR SC-001), also waits for the doctor on duty, on his bell, and he may act. A case without any response after 30 minutes is tagged in the list (`test_cli_routing.py`) | CLI BR-011, §7.3 (Trung) |
| BUG-01 | After an alarm symptom, S-026 said only "if it gets worse, go to the hospital" | The chatbot's danger card (D-47 wording, hotline button) first on the page instead of the Safety note. "Alert" stays on S-028 | ALR §7.3 (Tâm) |
| BUG-25 | A green tick beside "Not viewed" | A neutral "Report submitted" box that says what "Not viewed" means. No response time promised | ALR §7.3 (Tâm) |
| BUG-04 | Home showed the visit's blood pressure as "Normal" while a newer report was above threshold | Home shows the value reported after the visit first, with its label, date and source; the visit value below | HLT S-008 tiles (Ánh) |
| BUG-16 | Her own reports filled the notification list and pushed the doctor's reply down | The notice of her own new report is stored as read; an unread staff answer stays first | ACC FR-025, ALR FR-018 (Chi, Tâm) |
| BUG-10 | A pregnancy past the due date could not be set up | Accepted up to week 42; each refusal names its own reason; Home tells her to contact the hospital (`test_acc_setup.py`) | ACC scenario 3, S-007 (Chi) |
| BUG-11 | An earlier visit set in the doctor's reply did not appear in Appointments or on Home | A "Hẹn khám:" date in an answer, ahead and not booked, shows on Home and Appointments with "Book this visit" (TCI booking filled in). The sub-app books nothing (D-88) | APT §7 (Hải Anh) |
| BUG-18 | Overlapping appointments (10:00 and 10:07) | The simulated TCI booking takes 30-minute slots | APT §7 (Hải Anh) |
| BUG-12 | A sample doctor reply contradicted itself | The demo report answered "no danger sign yet" has no symptom (`persona.py`; the CSV seed is unchanged) | — |
| BUG-24 | Contrast below WCAG AA, small tap areas | Primary `#00803F`, accent `#C2410C`, tab label `#6F6F6F`, all ≥ 4.5:1; small buttons and links 44 px | UI tokens (Ánh, Chi) |

To confirm: the 30-minute booking slot and the past-due message (hospital / SME).

## Set from published sources in D-123 (proposed, every value Pending SME)

| ID | Finding | Fix | Source | Spec, owner to review |
|---|---|---|---|---|
| BUG-08 | No "severe" level | "Severe check" rows: blood pressure ≥ 160 systolic or ≥ 110 diastolic; blood glucose < 3.0 mmol/L. A severe value counts as an alarm: the danger card on S-028 / S-026, first in the nurse's Priority with a "Severe range" tag, only a doctor closes it. 140/90 with a severe symptom was already an alarm (D-122) | ACOG Practice Bulletin 222; NICE NG133; ADA level 2 hypoglycaemia | ALR BR-004a (Tâm), CLI BR-012 (Trung) |
| BUG-09 | Upper thresholds only; nothing for temperature or heart rate | Low "Report check" rows: systolic < 90 mmHg, blood glucose < 3.9 mmol/L, label "Below threshold": a case on S-026, never "Alert". Temperature and heart rate stay self-entered (HLT BR-003): "Advice" rows (≥ 38.0 °C or < 35.0 °C; > 120 or < 40 bpm) show a hint on S-023 to rest, measure again, report a symptom or call | MEOWS red triggers; MERC; ADA level 1; CDC Hear Her; WHO PCPNC | ALR BR-004a, BR-005 / D-17 (Tâm), HLT S-023 (Ánh) |
| BUG-13 | Missing symptoms | 7 alarm symptoms: fewer fetal movements, contractions before 37 weeks, fever ≥ 38 °C, fits or fainting, difficulty breathing or chest pain, sudden swelling of the face or hands, pain in the upper abdomen or under the ribs | CDC Hear Her; WHO PCPNC; RCOG GTG 57; ACOG PB 222 | ALR §6, D-73 (Tâm) |
| BUG-14, BUG-15 | 1200/80, 584 kg and very old dates accepted | "Valid range" rows: systolic 50–300, diastolic 20–200 mmHg and lower than the systolic, glucose 1.1–33.3 mmol/L, weight 30–250 kg, temperature 34–42 °C, heart rate 30–220 bpm; no measured time before this pregnancy | Team plausibility limits (home-meter range for glucose); D-16 stays open | ALR FR-014, §10 Q9 (Tâm), HLT S-024 (Ánh), ACC S-007 (Chi) |
| BUG-33 | A nurse could close an alarm-symptom case; a case could close without a reply | Must-escalate (BR-012) adds alarm symptoms, low and severe values; no case is closed, by either role, before a response is sent to the mother | WHO PCPNC and CDC: danger signs need an immediate medical assessment | CLI BR-012 (Trung) |

## SME / hospital / legal

| ID | Finding | Who |
|---|---|---|
| BUG-02 | The call button shows "1900 xxxx" | Hospital: real hotline (BOT §10 Q8). Not changed to 115: a button that dials 115 in a public demo with invented data could place real emergency calls |
| BUG-07 (text) | No approved guidance text | SME: D-120 drafts, ALR §10 Q24 |
| BUG-19 | Consent: no links, no mention that chat text goes to an AI service, no withdraw, export or delete | Legal (Law 91/2025/QH15), ACC |
| Chatbot | The wording after a miscarriage; the leg-cramp answer of the live model | SME; the knowledge base has no leg-cramp entry (D-119) |
| D-123 values | Every threshold, range and symptom above | A Thu Cuc obstetrician confirms or replaces each THRESHOLD_RULE row (D-15, D-16, DM-27) |

## Infrastructure

| ID | Finding | Note |
|---|---|---|
| BUG-28 | Reports vanish when the free server sleeps or restarts | **D-124 (proposed, free path chosen by the user):** `.github/workflows/keep-awake.yml` calls `/readyz` every 10 minutes so the service no longer sleeps, and the TCI home and demo panel say when the demo data was reset (`tests/integration/test_server_restart.py`). A deploy or a restart by Render still returns to the sample data. Real use needs the Starter plan with a persistent disk and `MB360_DB` on it (`adr-hosting.md`) |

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
