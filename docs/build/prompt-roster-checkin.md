# Prompt: roster page and shift check-in (lịch trực + bắt đầu ca)

Người phụ trách nhánh: **Trung** (`trung/roster-checkin`, tách từ `trung/auto-assign` @ `fd8aed8`, hoặc từ `main`
nếu `trung/auto-assign` đã được merge). Câu hỏi gốc của Hải Anh (20/12/2026): "có chỗ nào tổng hợp y tá nào ca nào
không" và "có chỗ nào để y tá nhận ca thì check-in không".

Cách dùng: dán khối dưới đây cho agent, mỗi lần một giai đoạn ("bắt đầu giai đoạn 0", rồi "duyệt, sang giai đoạn 1"…).

```text
Read AGENTS.md first and follow it. Work on branch trung/roster-checkin only. Answer me in Vietnamese.

CONTEXT
D-139 (proposed, branch trung/auto-assign) assigns every new case to one nurse who is present. Today a nurse is
present when STAFF_SHIFT covers the time and no STAFF_PRESENCE row (Away / Off) covers it (spec-CLI BR-025:
"There is no 'Start shift': being on the roster is being present"). The roster lives only in the seed: no page
shows it. This slice adds two things:
  Part 1 — a read-only roster page: who works which shift, and who is present now.
  Part 2 — shift check-in ("Bắt đầu ca"): a nurse on the roster is present only after she checks in.
Part 2 reverses decision 1 of D-139 and BR-025's "no Start shift". It needs a new decision (D-140, proposed) that
names what it replaces. Do not touch the assignment rules of BR-023 – BR-026 beyond what Part 2 states.

PART 1 — ROSTER PAGE (read only)
R1 Route GET /staff/{id}/roster, a "Lịch trực" item in the clinical-web nav. Visible to [DECIDE Q1].
R2 A week grid (Monday – Sunday, the week containing clock.now()) × the shifts found in STAFF_SHIFT (today:
   day 07:00 – 19:00, night 19:00 – 07:00). Each cell lists the nurses whose STAFF_SHIFT row covers that weekday
   and start time; the head nurse is marked. Today's column is highlighted.
R3 A "Now" panel: every nurse on shift at clock.now() with her state — Present / Away since HH:MM / Not checked in
   (Part 2) / Ended her shift — and her open cases (Not viewed + Viewed, R8 of D-139) against max_open_cases.
   The doctor on duty (STAFF.on_duty) is named; doctors have no STAFF_SHIFT rows, so they are not in the grid.
R4 Read from STAFF_SHIFT, STAFF_PRESENCE, STAFF and the open cases only; nothing is written. Use
   app/mb360/cli/duty.py and cli/assign.py (presence, open_cases); do not duplicate their rules.
R5 Editing the roster is out of scope (spec-CLI §10 Q30 is open: the hospital's real shifts are not known).
   The roster changes only through data/seed/generate_seed.py.

PART 2 — SHIFT CHECK-IN
R6 A nurse whose shift has started and who has not checked in for this occurrence of the shift sees
   "Bắt đầu ca" in the clinical header (and a one-line notice). Checking in records the time.
R7 Present (amends BR-025) = on shift AND checked in for this occurrence AND no Away / Off row covers the time.
   Not checked in → she gets no new case (BR-023 skips her) and is not a backup (BR-024 a).
R8 Not checked in [DECIDE Q3: grace minutes] after her shift start → treated as absent: her open cases (for
   example cases handed over to her by "Shift end" at the change of shift) move to a nurse present, by BR-023,
   lazily when a page reads them (no background job), with reason [DECIDE Q4]. The grace value is configuration,
   never a number in the code [DECIDE Q5: where it is stored], confirmation_status Pending SME.
R9 "Kết thúc ca" (BR-025) ends the check-in. Away / I'm back are unchanged and only possible after check-in.
R10 The head nurse sees "Not checked in" on the roster page (Part 1, R3) and in her banner when a nurse is
    absent past the grace (R8).
R11 Demo and tests must keep working at the fixed demo clock (27/09/2026 10:00) and on the live demo
    [DECIDE Q6: how the demo nurses are checked in].
R12 Clinical safety (AGENTS.md rule 7) unchanged; limits only from configuration tables.

QUESTIONS TO SETTLE WITH ME IN PHASE 0 (propose the most likely answer for each; do not decide alone)
Q1 Who sees the roster page: every nurse and the head nurse (recommended), doctors too?
Q2 How check-in is stored: extend STAFF_PRESENCE.status with 'On' (since = check-in, until = shift end; recommended,
   no new table) or a new SHIFT_ATTENDANCE table?
Q3 Grace after shift start before a nurse counts as absent (team draft 15 min, as in the first auto-assign prompt).
Q4 Reason of the move in R8: reuse "Late", or add "Absent" to CASE_ASSIGNMENT.reason?
Q5 Where the grace value lives (a new column on STAFF_SHIFT, or a small configuration table), Pending SME.
Q6 Demo: seed check-in rows for the nurses on shift at the demo NOW (recommended, through generate_seed.py), and on
   the live demo either an automatic check-in for the demo nurse (D-131 demo rule) or a manual click.
Q7 Screen ID for the roster page: ask the screens owner (Chi); until then mark [NEEDS CLARIFICATION: screen ID].

CHAIN AND OWNERS (AGENTS.md rule 4 and §7) — name every downstream file in the pull request
  docs/decisions.md D-140 proposed (Trung; reviewer Chi) → specs/spec-CLI.md v1.14.0: new FR-043 roster page,
  FR-044 check-in, BR-025 amended, new BR-027 absent after grace, §5.1 rows, §6 Staff Presence, §10 new questions
  (Trung; reviewer Tâm) → data/data-model-MB360.md and data/schema/schema-MB360.sql (Tâm) →
  data/seed/generate_seed.py, then the seed command (Hải Anh; never edit a CSV or seed-report.md by hand) →
  docs/ui-label-reference.md new labels in one group "Roster and check-in 20/12 (proposed D-140)" and
  docs/screen-list.md (Chi) → code and tests → docs/build/build-log.md.

PHASES — stop after each one, show me `git status` and the diff, and wait for my "ok". Commit only when I say so.

Phase 0 — Check and decide
  uv sync; uv run tools/check_env.py --repo; uv run python -m pytest -q (record the baseline);
  uv run tools/start_feature.py --check; uv run data/seed/generate_seed.py --check; uv run tools/check_data_model.py
  Read spec-CLI BR-019, BR-023 – BR-026, FR-038 – FR-042, §6, §10 Q28 – Q35; app/mb360/cli/assign.py, duty.py,
  queue.py (workload); docs/build/prompt-auto-assign.md. List every place that assumes "on the roster = present".
  Ask me Q1 – Q7 with your recommended answer for each. Stop.

Phase 1 — Decision and specs
  D-140 in docs/decisions.md (what it replaces in D-139 / BR-025). spec-CLI v1.14.0 as listed above, acceptance
  scenarios for both parts, labels in docs/ui-label-reference.md. Mark every open value [NEEDS CLARIFICATION] or
  Pending SME. Stop.

Phase 2 — Data
  Data model, schema, generate_seed.py, seed command, check_data_model.py. git status shows only intended files. Stop.

Phase 3 — Spec Kit
  uv run tools/start_feature.py CLI --name roster-checkin; --check before /speckit-plan and /speckit-tasks.
  No new package or service. Never edit the snapshot spec.md by hand. Stop.

Phase 4 — Implement (/speckit-implement), test first for every rule, fixed clock as tests/cli_helpers.py
  At least:
    - the roster grid lists each nurse in the right weekday × shift cell, the night shift crossing midnight included;
    - the "Now" panel shows Present / Away / Not checked in / Ended, open cases against the cap, the doctor on duty;
    - the roster page writes nothing; a role not allowed by Q1 gets 403;
    - before check-in a nurse on shift gets no new case and is not a backup; after check-in she does;
    - "Bắt đầu ca" twice → 409; off shift → 403; a doctor → 403;
    - not checked in past the grace → her open cases move to a nurse present, written once (idempotent), reason Q4;
    - End shift ends the check-in; Away before check-in → refused;
    - every existing D-139 test still passes (update set-ups to check nurses in where the rule now needs it,
      keeping each test's purpose), and the demo at NOW still opens with the seed C9 / C10 assigned to Trần Thị B.
  Stop.

Phase 5 — Verify and log
  Full suite (no new failure against Phase 0), start_feature --check, generate_seed --check, check_data_model.
  Run the app and walk: roster page → a nurse not checked in gets no case → she checks in → a new report reaches
  her → past the grace an absent nurse's case moves. Add the build-log entries. Show me the full diff. Do not
  commit, push or open a pull request until I say so.

STOP AND ASK ME when: two repository files disagree; a value is missing; a rule above conflicts with an existing BR
or test; you would need a new package, service or framework; you would touch .specify/, .agents/skills/ or
.claude/skills/; you would edit a seed CSV by hand; or a label is not in docs/ui-label-reference.md.
```
