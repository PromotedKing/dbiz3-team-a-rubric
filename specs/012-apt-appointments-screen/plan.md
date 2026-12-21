# Implementation Plan: APT — appointments read from the TCI host

**Branch**: built on `haianh/appointment-book-cta` and later branches | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md) (snapshot of `specs/spec-APT.md`)

> **Written after the code.** This slice was built between 14/11 and 18/12/2026 from the spec and the decision log, without its own plan and tasks. This file records the design as built, checked against the code and the tests on 21/12/2026. It is not evidence of a plan-first run.

## Summary

The mother sees her TCI appointments inside Mẹ & Bé 360: the next one on Home (S-008), the current list and the history on S-106, and Appointment notices on S-009. Booking and cancelling stay in the TCI app (APT BR-001). The repository has no real TCI app, so a **simulated host** (`/tci/…`) owns the appointment table, the booking form and the cancellation.

## Technical Context

**Language/Version**: Python 3.11+ (uv) — unchanged · **Primary Dependencies**: unchanged, no new package · **Storage**: no new table or column in `data/schema/`; the host keeps two tables of its own, `TCI_HOST_FEED` and `TCI_HOST_APPOINTMENT`, created only when the app is served (DM-04, D-77) · **Testing**: pytest · **Target**: FastAPI + Jinja2 pages, phone width

## Constitution Check

| Principle | How this slice complies | Status |
|---|---|---|
| I. The spec is the source of truth | FR-005, FR-009, FR-011 – FR-016, BR-001 – BR-005. Everything after D-86 is *proposed*; open questions stay open (table below) | PASS with a stated limit |
| II. Business rules are test-first | Every rule built has a test (tasks.md). Whether each test was written before its code cannot be shown for this slice | **Not shown** |
| III. Thin vertical slices | List and notices first, then booking hand-off, then the empty card and routine visits | PASS |
| IV. Synthetic data and no secrets | Fixtures come from `data/seed/generate_seed.py` (`appointment-demo.json`) | PASS |
| V. Humans approve every change | Pull requests; decisions D-88, D-108, D-122, D-126, D-129 still wait for the team | PASS with a stated limit |

## Project Structure

```text
app/mb360/tci_feed.py          # reads the host's appointments: current / history, next one (BR-002)
app/mb360/tci_booking.py       # simulated TCI host: list, booking form, confirmation, cancellation
app/mb360/appointment_demo.py  # demo fixtures and reminders, relative to the day of the build
app/mb360/visit_plan.py        # routine visits by gestational week (BR-005)
app/mb360/acc/routes.py        # GET /m/{id}/appointments (S-106)
app/mb360/acc/notices.py       # Appointment notices, a visit asked for in a staff answer (D-122)
app/mb360/templates/           # appointments.html, _appointment_*.html, _requested_visit.html, tci_booking*.html, tci_appointments.html
```

## Routes

| Method | Path | Owner | Result |
|---|---|---|---|
| GET | `/m/{user_id}/appointments?tab=` | sub-app, S-106 | Read-only list, "Lịch hiện tại" / "Lịch sử đặt"; 404 without her own session |
| GET | `/tci/appointments?tab=` | simulated host | The host's own list |
| GET, POST | `/tci/booking…` | simulated host | Form, confirmation, booking; an error is shown at its field |
| POST | `/tci/appointments/{id}/cancel` | simulated host | Cancels the owner's own appointment once |

## Complexity Tracking

| Item | Why it matters | What the code does until it is answered |
|---|---|---|
| Spec US-1 #1 and US-2 #3 against D-108 | The scenarios say Home shows no card and no booking button without an appointment; FR-016 (D-108, proposed) says it shows a calendar card with the hand-off | The code follows FR-016. The two scenarios need the APT owner's wording once D-108 is accepted |
| §10 Q9 — return from the TCI booking page | How the real app comes back is not known | A signed cookie tied to her session shows "Về Mẹ & Bé 360" (simulation only) |
| §10 Q12 — routine schedule `[NEEDS CLARIFICATION]` | Clinical content | The WHO 2016 eight-contact weeks, shown with their source |
| S-010 Q3 / Q4 — when a reminder is sent | FR-009 | One day before, created when Home or S-009 is opened; no scheduler, no push |
| Slot length and opening hours | FR-004 belongs to the hospital | 30-minute slots, 07:00 – 20:00, at most 30 days ahead, in the simulation only (D-122) |
