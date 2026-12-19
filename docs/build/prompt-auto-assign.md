# Prompt: build the case auto-assignment flow (tự giao ca)

Người phụ trách nhánh: **Trung** (`trung/auto-assign`, tách từ `main` @ `bdaba57`, 19/12/2026).
Nguồn nghiệp vụ: doc "Đề xuất: tự giao ca cho luồng y tá – bác sĩ (Mẹ & Bé 360)", trạng thái Proposed, giả định làm việc G1 – G7.

Cách dùng: mở Claude Code (hoặc Antigravity) ở gốc repo, trên nhánh `trung/auto-assign`, dán toàn bộ khối dưới đây làm tin nhắn đầu tiên. Agent dừng sau mỗi giai đoạn để người xem diff.

---

```text
You are working in the dbiz3-team-a repository (Mother & Baby 360°) on branch trung/auto-assign.
Read AGENTS.md first and follow it in full. Write every repository file in English, in the style of
the existing files. Talk to me in Vietnamese.

GOAL
Replace "every nurse sees a free case and someone takes it" (D-125 "Take case") with automatic
assignment: when a case is created the system assigns it at once to ONE nurse on shift. Other staff
see it read-only. If the assignee does not acknowledge it in time, the case moves by itself to the
backup, then to the head nurse (at night, with no head nurse: the doctor on duty). This is decision
D-139 (Proposed). It keeps most of D-125 – D-134 and changes three points:
  - D-125: "Take case" stays only for a case with nobody assigned.
  - D-131: "Nothing moves by itself" is replaced by timed escalation. At shift end, open cases are
    reassigned with a handover note instead of becoming free.
  - D-132: continuity becomes the first assignment rule instead of a hint.

BUSINESS RULES TO BUILD (the proposal; numbers are team working assumptions, see G1 – G7)

R1 Assignment at creation. When ALR opens a case (app/mb360/alr/cases.py open_case and
   open_chatbot_case), pick the assignee in this order and stop at the first match:
   1. A nurse on shift, clocked in and not Away, who already holds an OPEN case of the same mother
      in the current shift, and holds fewer than her max_open_cases (continuity, G3).
   2. Among nurses on shift who are clocked in and not Away: fewest open cases; tie → the one whose
      last assignment is oldest. A nurse at max_open_cases is skipped unless everyone is at the cap;
      then assign the least loaded anyway and notify the head nurse (night: doctor on duty) (G4).
   3. No nurse clocked in → the backup (R3).
   4. Nobody → the case stays unassigned, shown first on the head nurse's "Assign cases" page with
      "Nobody assigned"; any nurse on shift may use "Take case" (current D-125 behaviour).
   Set CARE_CASE.claimed_by / claimed_at to the assignee and write a CASE_ASSIGNMENT row.

R2 Read-only for others. Only the current assignee, the head nurse on shift and, for an escalated
   case, the doctor (BR-011) may act on a case. Others see it read-only (keep the existing rule).

R3 Backup (G2). Day shift: the nurses on shift back each other up (the backup of a case is the other
   clocked-in nurse with the fewest open cases). Night shift (one nurse): the backup is the doctor on
   duty. Head nurse is never the backup; she is the next level.

R4 Acknowledge. Every case has an "Acknowledge" action for the assignee (an Urgent case shows a modal
   pop-up that can be closed only by "Acknowledge"). Acknowledging, or any action on the case
   (guidance, escalate, close), counts as opened. Store acknowledged_at on the CASE_ASSIGNMENT row.

R5 Timed escalation from RESPONSE_RULE (G1, never hard-coded):
   - not opened within take_within_min of the current assignment → reassign to the backup;
   - still not opened act_within_min after the case was created → reassign to the head nurse on
     shift (no head nurse on shift → doctor on duty);
   - Urgent only: no reply to the mother doctor_after_min after creation → notify the doctor on duty
     and allow the existing BR-020 take-over.
   Current seed values (keep confirmation_status = 'Pending SME'): Urgent 5 / 10 / doctor 15,
   High 15 / 30, Routine 30 / 120 minutes.
   If reusing take_within_min / act_within_min this way conflicts with the current BR-017 meaning or
   its tests, STOP and ask me before changing either.

R6 Lazy evaluation, no background job. Write one function, e.g. app/mb360/cli/assign.py
   effective_owner(conn, case_id, now), that compares the assignment time with RESPONSE_RULE and
   returns who answers for the case now. Every page that lists or shows cases, the banner and every
   permission check call it. When it finds the owner changed, it writes the CASE_ASSIGNMENT row and
   updates claimed_by once (idempotent: a second call writes nothing). Use the `now` passed in
   (app/mb360/clock.py), never datetime.now() directly. The hosted demo on Render sleeps, so nothing
   may depend on a timer running.

R7 Shift presence. A nurse has "Start shift", "Away" / "Back" and "End shift" in the clinical header.
   - Not started 15 minutes after her shift start → treated as absent: new cases skip her and her
     open cases go to the backup (lazy, R6).
   - Away → new cases skip her; her open cases keep their timers.
   - "End shift" is refused while she holds an open case without a handover note. The note has three
     required fields: current status, what was done, what is next (G6). After End shift her open
     cases are reassigned to the next shift's nurses by R1, reason "Shift end", carrying the note.
   Keep D-131's demo rule: the demo nurse works both shifts so the demo runs at any hour.

R8 Doctor. Escalation to the doctor keeps BR-011 (responsible doctor, on-duty fallback). An escalated
   case not opened by the doctor within the existing BR-011 30-minute widening → notification to the
   doctor on duty through the existing Notifications list (S-059). Do not add SMS, push or any other
   service (G7, AGENTS.md §2).

R9 No new staff role (G5). "Primary" and "backup" are positions computed from the roster, not roles.

R10 Clinical safety (AGENTS.md rule 7): the word "Alert" stays only for an above-threshold report;
    thresholds only from THRESHOLD_RULE; response limits only from RESPONSE_RULE.

DATA CHANGES (keep the chain order: decisions → spec → data model → schema → seed → screens → code)
  - STAFF_SHIFT: add max_open_cases INTEGER NOT NULL CHECK (BETWEEN 1 AND 50), seed 8 (G4).
  - New SHIFT_ATTENDANCE: attendance_id (UUID), staff_id → STAFF, shift_id → STAFF_SHIFT,
    shift_date (DATE), started_at (DATETIME, nullable), away_since (DATETIME, nullable),
    ended_at (DATETIME, nullable).
  - New CASE_ASSIGNMENT: assignment_id (UUID), case_id → CARE_CASE, staff_id → STAFF (nullable for
    "Nobody assigned"), assigned_at (DATETIME), reason ENUM (Created / Continuity / Late to backup /
    Late to head nurse / Late to doctor on duty / Absent / Shift end / Manual / Taken),
    assigned_by → STAFF (nullable; set for Manual), acknowledged_at (DATETIME, nullable),
    handover_status, handover_done, handover_next (TEXT ≤ 500, required when reason = Shift end).
  - Seed roster (G2): day 07:00 – 19:00 two nurses + the head nurse; night 19:00 – 07:00 one nurse.
    Add CASE_ASSIGNMENT rows for every seeded open case so the seed stays consistent with claimed_by.
  - Seed is changed ONLY through data/seed/generate_seed.py; never edit a CSV or seed-report.md.
    New seed files take the next numbers after 28_STAFF_SHIFT.csv.
  - Update data/data-model-MB360.md: §2 entity count, §4 ERD and relationship count, §6, §8
    (where each rule is enforced).

PHASES — stop after each one, show me `git status` and the diff, and wait for my "ok".

Phase 0 — Check
  uv sync
  uv run tools/check_env.py --repo
  uv run python -m pytest -q        (note the failures that already exist; test_profile_page is a
                                      known failure on main)
  Read: docs/decisions.md D-114, D-122, D-125 – D-138; specs/spec-CLI.md (§5.1, §5.2 BR-010 – BR-022,
  §6, §10 Q22, Q28 – Q31); specs/spec-ALR.md §6 Care Case; data/data-model-MB360.md; app/mb360/cli/
  (duty.py, queue.py, actions.py, routes.py, notices.py), app/mb360/alr/cases.py, app/mb360/clock.py,
  tests/cli_helpers.py. Report in Vietnamese what you will change and every conflict you found with
  the rules above. Do not edit anything yet.

Phase 1 — Decision and specs
  - docs/decisions.md: add D-139 (Proposed; owner Trung, reviewer Sang). State that G1 – G7 are team
    working assumptions made without interviews, that RESPONSE_RULE rows stay "Pending SME", and list
    which parts of D-125, D-131, D-132 it replaces.
  - specs/spec-CLI.md → v1.13.0 with a version-history line: change BR-014 (assignment at creation),
    BR-018, BR-019 (shift end → reassignment with handover), BR-022 (continuity is a rule); add new BRs
    for timed escalation, presence (Start shift / Away / End shift) and the cap; new FRs with their
    §5.1 Input/Output rows; §6 Shift Attendance and Case Assignment; §10: keep Q29 – Q31 open and add
    the questions behind G4 – G7 as new open questions with the working assumption written beside them.
    Do NOT mark any [NEEDS CLARIFICATION] or [PENDING CLIENT] item as resolved.
  - specs/spec-ALR.md §6 Care Case: claimed_by is filled when the case is created (owner Tâm — list
    this in the pull request as needing Tâm's review).
  - docs/ui-label-reference.md: add the new labels in the existing "English | Vietnamese" table:
    Start shift | Vào ca; Away | Tạm vắng; Back | Đã quay lại; End shift | Kết thúc ca;
    Acknowledge | Đã nhận; Handover note | Ghi chú bàn giao; Nobody assigned | Chưa có người
    (owner Chi — list for review).

Phase 2 — Data
  data/data-model-MB360.md, data/schema/schema-MB360.sql, data/seed/generate_seed.py, then:
  uv run data/seed/generate_seed.py           → must print OK
  uv run data/seed/generate_seed.py --check   → OK
  uv run tools/check_data_model.py            → OK
  git status                                  → only the files you intended

Phase 3 — Spec Kit
  uv run tools/start_feature.py CLI --name auto-assign     (creates specs/013-cli-auto-assign/)
  uv run tools/start_feature.py --check
  then /speckit-plan, /speckit-tasks (run --check before each). The plan must list no package or
  service beyond pyproject.toml. Never edit the snapshot spec.md by hand.

Phase 4 — Implement (/speckit-implement), test first for every rule
  Tests in tests/integration/test_cli_auto_assign.py (and unit tests if useful), using a fixed `now`
  as tests/cli_helpers.py does. At least:
    - a new case goes to the least loaded clocked-in nurse;
    - a second case of the same mother goes to the nurse holding her first open case;
    - a nurse at max_open_cases is skipped; all at the cap → least loaded + head nurse notified;
    - another nurse sees the case read-only and gets 403 on its actions;
    - Urgent not acknowledged after 5 min → backup; after 10 min → head nurse; night → doctor on duty;
    - effective_owner called twice writes one CASE_ASSIGNMENT row (idempotent);
    - Urgent with no reply after 15 min → notification to the doctor on duty;
    - not started 15 min after shift start → new cases skip her, her open cases go to the backup;
    - Away → skipped for new cases;
    - End shift refused without the three handover fields; accepted with them, cases reassigned with
      reason "Shift end" and the note visible to the next nurse;
    - a night shift 19:00 – 07:00 crossing midnight computes limits correctly;
    - the Urgent pop-up appears only for Urgent cases and only for the assignee;
    - the doctor's board still shows only "Escalated to doctor" and "Resolved" (D-114);
    - "Take case" appears only on a case with nobody assigned.
  UI: header buttons (Start shift / Away / End shift), handover form, Urgent pop-up with Acknowledge,
  default case tab "Mine" for nurses, assignee name on every case row, "Nobody assigned" first on the
  head nurse's "Assign cases" page, manual reassignment there with a required reason.

Phase 5 — Verify and log
  uv run python -m pytest -q   (no new failure compared with Phase 0)
  uv run tools/start_feature.py --check
  uv run data/seed/generate_seed.py --check
  Start the app (uv run python -m uvicorn mb360.main:app --app-dir app --reload), open /staff, and
  walk through: mother sends an above-threshold report → case assigned → other nurse read-only →
  wait/advance the demo clock → backup → head nurse → End shift with handover.
  Add one entry per agent run to docs/build/build-log.md.
  Then show me the full diff. Do not commit, do not push, do not open a pull request until I say so.
  When I say so: commit on trung/auto-assign only, never on main.

STOP AND ASK ME when: two repository files disagree; a value is missing; a rule above conflicts with
an existing BR or test; you would need a new package, service or framework; you would touch a file in
.specify/, .agents/skills/ or .claude/skills/; or you would edit a seed CSV by hand.
```
