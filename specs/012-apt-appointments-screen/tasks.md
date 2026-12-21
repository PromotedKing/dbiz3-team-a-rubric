# Tasks: APT — appointments read from the TCI host

**Input**: `specs/012-apt-appointments-screen/` — plan.md, spec.md (US-1, US-2, FR-005, FR-009, FR-011 – FR-016, BR-001 – BR-005)

> Written on 21/12/2026 from the finished code. A task is ticked when its code and its test exist and the test passes.

**Out of scope**: a real TCI interface, push notifications, a scheduler, any appointment table in the MB360 schema (DM-04).

## Phase 1: read the host's appointments (US-2)

- [X] T001 `app/mb360/tci_feed.py` — current and history from one query, next appointment (FR-005, FR-011) — `test_tci_booking.py::test_host_history_matches_visits_and_empty_tabs`, `test_appointment_demo.py::test_plain_seed_has_no_host_appointments`
- [X] T002 S-106 `GET /m/{id}/appointments`, link to the visit's day (FR-011, FR-012) — `test_tci_booking.py::test_mb360_appointments_round_trip`
- [X] T003 Reminder notices and the S-010 switch (FR-009, FR-013, FR-014) — `test_appointment_demo.py::test_appointment_filter_read_and_list_redirect`, `::test_switch_off_stops_new_reminders_but_keeps_received_notices`

## Phase 2: booking stays in the TCI app (US-1)

- [X] T004 Simulated host: booking, slot conflicts, cancellation by the owner only (BR-001, BR-002) — `test_tci_booking.py::test_booking_replay_conflicts_and_owned_cancellation`, `::test_booking_rejects_invalid_slot`
- [X] T005 One notice for each booking and cancellation (FR-015) — `test_tci_booking.py::test_booking_and_cancellation_notices_ignore_reminder_switch`
- [X] T006 Obstetrics fixed, "any obstetrician" (BR-004) — `test_lecturer_review_1209.py::test_booking_has_no_specialty_or_mode_step`, `::test_any_obstetrician_books_the_first_doctor`

## Phase 3: Home

- [X] T007 Card for the next appointment, calendar card without one (FR-005, FR-016) — `test_tci_booking.py::test_home_empty_appointment_card_states`, `test_appointment_demo.py::test_accounts_open_home_with_tomorrow_card_and_no_appointment_case`
- [X] T008 Routine visits by week (BR-005) — `test_lecturer_review_1209.py::test_next_routine_visit_follows_the_weeks`, `::test_home_shows_the_routine_visit_and_the_weekly_check`
- [X] T009 Three demo mothers, one per appointment case (D-145) — `test_appointment_demo.py::test_three_listed_mothers_cover_the_cases_and_agree_with_their_visits`

## Phase 4: Polish

- [X] T010 Walk the booking flow on a running app — 21/12/2026, over HTTP: past day, missing reason, 09:17 and 23:00 refused; a valid booking changes the card on Home (`docs/build/test-report.md` §4)
- [ ] T011 Team accepts or changes the proposed decisions D-88, D-108, D-122, D-126, D-129; then spec US-1 #1 and US-2 #3 are reworded
