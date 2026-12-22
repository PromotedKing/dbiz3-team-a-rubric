---
description: "Tasks: Doctor's instructions reviewed after each visit (D-175)"
---

# Tasks: Doctor's instructions reviewed after each visit (D-175)

- [X] T001 Tests first in `tests/integration/test_instructions_per_visit.py`; all fail
- [X] T002 `cli/instructions.py`: `review`, `mothers`, `may_review`, `save_review`; `save_instruction` uses it
- [X] T003 `alr/reports.py` source label, with `cli/case_detail.py` and `hlt/dashboard.py` that read it
- [X] T004 `alr/notifications.py` `notify_instructions`; `audit.py` for a mother with no case
- [X] T005 Routes, menu entry, `staff_mothers.html`, `staff_mother.html`, link on `case.html`
- [X] T006 S-025A order, dates on S-023 and S-027; labels
- [X] T007 Adapt the tests of the replaced rule (edit in place, doctor menu)
- [X] T008 Specs, screen specs, lists, ADR, decisions, build log; snapshots refreshed
- [X] T009 Mark of a missed check-up; S-010 line; Screen ID S-107 with its screen spec
- [ ] T010 A doctor confirms spec-CLI §10 Q41 (1) – (3); Chi confirms S-107 and ACC §10 Q25
