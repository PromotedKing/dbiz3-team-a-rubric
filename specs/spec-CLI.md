# Spec Document: Clinical Escalation (Nurse + Doctor)

| Field | Value |
|---|---|
| Module ID | `CLI` |
| Module name | Clinical Escalation — UI: "Cases to handle" / "Mother quick profile" (web, for Nurse and Doctor) |
| Spec version | v1.18.0 (22/12/2026: D-174 proposed — §5.3 E-8, who opened or changed a case; Trung to review) — v1.17.0 (22/12/2026: the clinical web takes the rest of the team's design canvas "Ref UI màn Y tá v8 / BS v1 / ĐDT v2" and gets screens for BR-028 (D-171, proposed) — FR-047 in-page reminders and the nurse's notifications, BR-029 reminder times from RESPONSE_RULE, FR-033 without a "Hand back" button, §7.6); v1.16.0 (21/12/2026: a case a doctor holds and does not answer in time — BR-028 it goes to the head nurse after `act_within_min`, who gives it to the doctor on duty, the backup doctor on duty or the responsible doctor ("Give to another doctor", FR-046); BR-015 note; §6 Staff `backup_on_duty`, Case Assignment reasons "Doctor overdue" and "Backup doctor"; §10 Q40 — D-170 proposed) — v1.15.0 (20/12/2026: assignment rules after the team's flow review — FR-044 the start of shift is recorded at the nurse's first request (no "Start shift" button); FR-045 "Pass to another doctor"; BR-023 a nurse on the roster when nobody is present, an Urgent case to the doctor on duty; BR-024 "handled" = guidance, escalation or closing, the clock starts again after the head nurse, the system, a shift end or an absence, the head nurse's window, the system reassigns when no head nurse is present, the doctor on duty backs up a lone nurse; BR-026 load in points (`load_weight`, `max_load` 16); BR-027 grace 10 min; FR-038, FR-040, FR-041, BR-017, BR-020, BR-025 amended; §6 Response Rule, Staff, Staff Shift, Case Assignment; §10 Q39 — D-169 proposed, from the team's flow review of 20/12/2026) — v1.14.0 (20/12/2026: roster page and shift check-in — FR-043 a read-only roster page; FR-044 "Start shift": a nurse is present only once she has started her shift; BR-025 amended (reverses D-167's "no Start shift"); BR-027 a nurse who has not started her shift past the grace is absent and her open cases move (reason "Absent"); FR-034, FR-040, FR-041 amended; US-6, US-7; §6 Staff Shift `checkin_grace_min`, Staff Presence status `On`, Case Assignment reason "Absent"; §10 Q36 – Q38 — D-168 proposed, from Hải Anh's questions of 20/12/2026) — v1.13.0 (19/12/2026: automatic assignment of cases — BR-023 a new case is given to one nurse at once; BR-024 it moves by itself when nobody acknowledges it; BR-025 Away and End shift with a handover note; BR-026 a cap of open cases per nurse; BR-014, BR-015, BR-017 – BR-020, BR-022 amended; FR-038 – FR-042; US-5; §6 Case Assignment, Staff Presence, Staff `max_open_cases`; §10 Q32 – Q35 — D-167 proposed, built on the team's working assumptions G1 – G7, no interview yet) — v1.12.0 (19/12/2026: after comparing the case flow with clinical work-distribution software (`docs/build/cli-workflow-benchmark.md`) — BR-017 time limits by level from RESPONSE_RULE; BR-018 someone answers for every open case; BR-019 shifts from STAFF_SHIFT and "Hand back"; BR-020 the doctor on duty takes over an urgent case nobody took; BR-021 only Urgent interrupts; BR-022 a mother's cases prefer her nurse; FR-032 – FR-037; §6 Response Rule, Staff Shift; §10 Q29 – Q31 — D-130 – D-132 proposed) — v1.11.0 (18/12/2026: lecturer review of 09/12/2026 — BR-014 one nurse answers for one case ("Take case"), only a nurse on shift acts; BR-015 head nurse assigns; BR-016 urgent cases pushed by level on every page; FR-029 – FR-031; E-6, E-7 — D-125 proposed) — v1.10.5 (17/12/2026: BR-012 adds alarm symptoms, severe and low values; no case is closed without a reply to the mother — D-123 proposed) — v1.10.4 (17/12/2026: BR-011 on-duty fallback and 30-minute widening, Priority puts alarm signs first — D-122 proposed) — v1.10.3 (17/12/2026: BR-010 checked on every write, D-121 proposed) — v1.10.2 (07/12/2026: the Doctor's case board shows only "Escalated to doctor" and "Resolved" — D-114 proposed) — v1.10.1 (25/11/2026: bilingual interface preference in the shared clinical header; D-110 proposed) — v1.10.0 (18/11/2026: the permission rules of v1.9.0-draft are now built — BR-010 visibility, BR-011 routing, BR-012 must-escalate, FR-026 / FR-027; STAFF gains `availability` and `on_duty`; the duplicate §10 Q15 split into Q15 and Q26) — v1.9.3 (17/11/2026: "Notifications" list built inside the clinical web for both roles — S-059, the nurse bell as one more way into her "Not viewed" queue beside D-104's in-list signals, the escalation line for the doctor; D-109 proposed, see §10 Q5) — v1.9.2-draft (17/11/2026: implementation answers from Trung — one page per screen with role-based content, role read from the session, routes `/staff/{id}/…` unchanged, sign-in by staff username + shared password — D-107 proposed; D-103 clarified: S-061D / S-064D are role views of the same pages, not separate pages) — v1.9.1-draft (17/11/2026: the Nurse and the Doctor have separate screens — S-061 / S-064 for the Nurse, new S-061D / S-064D for the Doctor; the nurse list is sorted by "Priority" with a "Waiting" column and no "Notifications" button — D-103 to D-106 proposed) — v1.9.0-draft (16/11/2026: visibility by role and by assignment, routing of an escalated case to the on-duty doctor when the responsible doctor is away, nurse must-escalate rule, medicine guidance rule — D-96 to D-99 proposed, §10 Q21 – Q24) — v1.8.1 (17/11/2026: §10 Q5 decided — the nurse's S-061 opens on "Not viewed", D-102 proposed) — v1.8.0 (07/11/2026: v1.0.0 app and hosting — Session 11 EARS lines (§5.3), Overview and Case board (D-85), shared password (D-82)) — v1.7.0 (14/10/2026: chat transcript in the hand-over — FR-003, BR-009, D-78) — v1.6.3 (30/09/2026: data-model review decisions applied — DM-02, DM-05, DM-10; responsible doctor D-68; 29/09/2026: fetal heart rate reference range aligned with the latest MVP Scope; review 29/09/2026: CLI-01 – CLI-06, X-02, X-04, X-07 / DM-25 data types; Doctor permissions per screen-spec fix #4) |
| Author (team member) | Trung (drafted 16/09/2026); v1.9.0-draft permissions change, v1.9.1-draft screen split and v1.9.2-draft implementation note: Ánh + Chi (16/11/2026, 17/11/2026); v1.9.3 notification list: Trung (17/11/2026); proposed v1.10.1 language preference: Hải Anh, 25/11/2026 — diagrams checked node by node by Tâm, 17/09/2026 (verifier ≠ converter); v1.13.0 automatic assignment: Trung (19/12/2026); v1.14.0 roster and check-in: Trung (20/12/2026); v1.15.0 assignment rules: Trung (20/12/2026); v1.16.0 doctor overdue: Trung (21/12/2026); v1.17.0 design canvas screens: Trung (22/12/2026) |
| Date | 22/12/2026 |
| Status | Draft |
| Approved by (Client role) | *pending* |
| DBIZ2 source | Function List rows `F-055`–`F-071`, `F-098`–`F-099`, `F-128`–`F-130`, `F-138` (23 rows); Screens `S-054`–`S-069` |

---

## 1. Purpose and scope (mandatory)

This module closes the safety loop that `ALR` opens: the nurse reviews cases created by the mother (above-threshold reports, reports with symptoms, chatbot questions the mother agreed to pass to a nurse) and decides whether to handle the case herself or escalate it to a doctor; the doctor reviews escalated cases with the full context of the mother, sends guidance and closes the case. The scope is the **minimum workflow** needed to close a case created by the mother, not a full doctor workstation.

**Terminology (X-04).** "Doctor's instructions" (UI; entity Watch-Flag, `spec-HLT.md` §6) = the **watch-flag** of MVP v8 §5.

**MVP functions → FRs and screens (CLI-04).** MVP v8 §4 lists the supporting clinical functions; this table shows where each one is met.

| MVP function (MVP v8 §4) | Role | Met by | Screen |
|---|---|---|---|
| Process Medical Alerts | Nurse | FR-001, FR-002, FR-020 (queue of "Not viewed" cases); FR-004 "Mark as viewed" | S-061, S-064 |
| Triage Patient | Nurse | FR-004 Mark as viewed, FR-024 Send guidance, FR-019 Escalate to doctor, FR-016 Close case (not escalated) | S-064 |
| Access Patient Dashboard | Nurse, Doctor | FR-006 – FR-008, FR-010, FR-014, FR-015 (Mother quick profile) | S-064 (Nurse), S-064D (Doctor) |
| Review Escalated Cases | Doctor | FR-002 with the default filter "Escalated to doctor" (CLI-02); FR-003 | S-061D, S-064D |
| Provide Consultation | Doctor | FR-024 Send guidance, FR-025 Doctor's instructions — written consultation (D-58) | S-064D |
| Update Patient Status | Doctor | FR-016 / FR-021 "Close case" on an escalated case → Resolved = clearing the red flag (D-44) | S-064D |

**In scope**

- Web dashboard for **two roles: Nurse and Doctor** (D-28). The header shows the role + the name of the signed-in user ("Nurse: Trần Thị B" / "Dr. Nguyễn Văn A").
- A single **"Cases to handle"** table (S-061) combining cases from 3 sources: Metric report, Symptom, Chatbot (D-18, D-34, D-41); filtered by the 4 statuses + "All"; the Nurse's list is sorted by "Priority" by default, the Doctor's by "Newest" (D-104, proposed).
- **Mother quick profile + case handling** (S-064): profile, medical history, Doctor's instructions, the case's Report block (for a chatbot case: the mother's question and the whole conversation it belongs to — D-78), metric history ("From visit" and "Doctor-assigned" data), latest visit, visit history. The mother's **self-tracked metrics are not shown** to clinical staff — they are for her own reference (CLI-01).
- **Case-handling actions:** Mark as viewed (nurse only), Escalate to doctor (nurse), Send guidance to the mother, Close case (D-18, D-24, D-29, D-37, D-43 as revised). The doctor acts on cases "Escalated to doctor" (CLI-02).
- **Add / edit Doctor's instructions** (doctor only), including "Above-threshold guidance" chosen from a template and/or custom-written (D-24, D-29).
- **Who sees which cases (D-96, proposed):** a nurse sees all cases and all mothers; a doctor sees the mothers for whom he is the active responsible doctor; an on-duty doctor also sees the mothers of a responsible doctor who is marked Away, only while that doctor is Away (BR-010).
- **Routing of an escalated case (D-97, proposed):** when the nurse clicks "Escalate to doctor" the system picks the receiving doctor itself — the responsible doctor, the on-duty doctor if the responsible doctor is Away, or a fail-safe (BR-011). The nurse never has to remember which doctor looks after which mother.
- **Separate screen designs per role (D-103, proposed):** the Nurse and the Doctor each have their own design of the two screens — `S-061` and `S-064` for the Nurse, `S-061D` and `S-064D` for the Doctor. They are **role views of the same two pages**, not separate pages: one page per screen, whose content depends on the signed-in role (D-107, proposed). The Nurse has no "Notifications" button; the Doctor keeps it (D-105, proposed).
- **Nurse limits (D-98, D-99, proposed):** a nurse cannot close a must-escalate case (BR-012) and does not advise on medicines that no doctor prescribed (BR-013).
- **Roster and start of shift (D-168, proposed):** every staff member can see who works which shift this week and who is working now, read-only (FR-043); a nurse starts her shift with "Start shift" and is given cases only from then on (FR-044, BR-025, BR-027).
- **Assignment rules after the flow review (D-169, proposed):** the start of shift is recorded at a nurse's first request; with nobody present a case goes to a nurse on the roster, an Urgent one to the doctor on duty; load counts in points by level; an acknowledged case nobody acts on still moves; the head nurse has a time limit too, and the system reassigns when she is not there (FR-044, FR-045, BR-023 – BR-027).

**Out of scope**

- Free-text search (Search), Daily Schedule, Recent Messages / Messages (general messaging), START CALL / Call (video / telehealth — Figure 9), SpO2, the "via Bluetooth" label (Hardware Device Auto-Sync = Won't), document links (Prescription, Call Recording, 4D Ultrasound, Blood Test, Scan Results, Screening Results) — not part of the MVP.
- **Quick notes** (DBIZ2 F-065 — per-person notes on S-061) — **Won't** (CLI-03): not in MVP v8.
- A "false alarm" label (FR-018), a notification to the doctor when a case is closed (FR-022), the mother's phone number / emergency contact and call button (FR-023) — **Won't** (CLI-05): no devices, no calls, no screen.
- Push / SMS notifications to the doctor — the escalation notification is shown inside the clinical web (ALR-03).
- The "Risk Level: HIGH" scale and the Critical / Warning / Normal legend — the MVP uses only the 3 threshold labels Normal / Above threshold / Not assessed (D-17).
- E-prescribing and writing back to the medical record / editing the EDD (Figure 9, Figure 10) — "Deep Two-Way HIS/EMR Integration" is Won't.
- Doctors / nurses managing their own work schedule — outside the MVP functional scope. The **duty roster** (who is present, who is on duty) is not kept in this system: in the MVP each Doctor's availability and on-duty status are seed data; later they are read from the hospital's own roster (D-97, §10 Q22). A **head-nurse** role is not in the MVP. *(D-168, proposed:)* the nurses' shifts (Staff Shift, seed data since D-131) are shown read-only on the roster page (FR-043) and a nurse records when she starts her shift (FR-044); creating or editing the roster stays out of scope (§10 Q30).
- The mother's side of creating reports / cases — belongs to `ALR` (and `BOT` for chatbot cases). This module only receives and handles cases.

**Depends on**

- `ALR` defines the **Case** entity, the status set, the threshold labels, Guidance Template and Staff Response (`spec-ALR.md` §6, D-41).
- `HLT` for Health Metric Record, Visit and Watch-Flag ("Doctor's instructions") — this module is where Watch-Flag is **written**.
- `ACC` / the web sign-in system for clinical staff (S-054, S-060) — D-01 (sub-app) applies only to the mother's side; web sign-in `[NEEDS CLARIFICATION: §10 Q11]`.

## 2. Actors (mandatory)

| Actor | Role in this module | Where it comes from |
|---|---|---|
| Nurse | Primary — views the queue, Mark as viewed, Escalate to doctor, Send guidance, Close case **only for cases not escalated to a doctor** (and not a must-escalate case, BR-012) | MVP v8 §3, §5 "Nurse Triage & Alert Verification"; D-29, D-37 |
| Doctor | Primary — reviews cases **"Escalated to doctor"** (default filter on S-061), sends guidance and closes them (clears the red flag — D-44); adds / edits Doctor's instructions. Other cases are view-only for the doctor; the doctor does not "Mark as viewed" and does not escalate (D-43 as revised, CLI-02) | Function List `Actor` column; MVP v8 §4 (Review Escalated Cases, Provide Consultation, Update Patient Status), §5 "Doctor Escalation & Follow-up"; D-29, D-37 |
| Doctor on duty | Not a separate role: a Doctor whose `on_duty` is true. Receives the escalated cases of a responsible doctor who is marked Away, and sees that doctor's mothers while he is Away (D-96, D-97, proposed) | Team decision 16/11/2026 (permissions task) |
| System | Secondary — changes status, records history, resolves the receiving doctor, sends notifications | Function List `Actor` column |

## 3. User scenarios and acceptance criteria (mandatory)

### US-1 (P1): Nurse works through the case queue

**Journey.** As a `Nurse`, I want to `see new cases, verify them and decide whether to handle them myself or escalate to a doctor`, so that `only cases that really need a doctor reach a doctor, and the mother gets a response early`.

**Acceptance scenarios**

1. **Given** the nurse is signed in, **When** she opens S-061, **Then** the header shows "Nurse: [name]" and the "Cases to handle" table shows the filter "Not viewed", sorted by "Priority": cases "Above threshold" and "Not viewed" first, then every other case by waiting time, longest first (D-102, D-104, proposed; §10 Q5). A "Waiting" column shows how long each case has waited, and "Home (n)" shows the number of "Not viewed" cases. The nurse has no "Notifications" button (D-105, proposed).
2. **When** she selects Not viewed / Viewed / Escalated to doctor / Resolved / All, **Then** the table shows only cases in that status.
3. **Given** there are no cases, **Then** "No cases to handle." is shown.
4. **When** she clicks "View report ›" on a row, **Then** S-064 opens with that case's Report block.
5. **When** she clicks "Mark as viewed", **Then** the status → "Viewed"; the mother sees the same status name on S-026 / S-029 (D-18).
6. **When** she clicks "Escalate to doctor", **Then** the status → "Escalated to doctor" **and** the system sends a high-priority notification to the **receiving doctor** resolved by FR-026 — the responsible doctor, or the on-duty doctor when the responsible doctor is Away (D-97, proposed; `spec-ALR.md` FR-009). The nurse does not choose the doctor; before she confirms she sees "Will be sent to: Dr. …". If the case is still "Not viewed", the system first records a "Viewed" step (D-43).
7. **When** she chooses a guidance template and/or writes text and clicks "Send guidance", **Then** the mother sees the guidance on S-026; **the case status does not change** (D-37).
8. **Given** the case has **not** been escalated to a doctor, **When** the nurse clicks "Close case", **Then** the status → "Resolved". **Given** the case is "Escalated to doctor", **Then** the "Close case" button is hidden / disabled for the nurse (D-37). **Given** the case is a must-escalate case (BR-012: threshold label "Above threshold", or a chatbot case with the danger flag), **Then** the "Close case" button is hidden / disabled for the nurse and "Escalate to doctor" is the way to move it on (D-98, proposed).
9. **Given** a nurse is signed in, **Then** the "Doctor's instructions" block is view-only: no "Edit" button, no form.
10. **Given** a nurse answers a mother's question about a medicine, **When** the question is about starting, stopping or changing a medicine, a missed dose, a side effect, or a medicine / vitamin / supplement / herbal product that no doctor prescribed, **Then** the nurse does not advise: the system offers the safe template (BR-013) and she escalates. The nurse may only restate what a doctor has already written in the system for this mother (D-99, proposed).

### US-2 (P1): Doctor handles an escalated case

**Journey.** As a `Doctor`, I want to `see an escalated case with the mother's full context and decide`, so that `the case is closed with appropriate guidance`.

**Acceptance scenarios**

1. **Given** the doctor signs in, **When** S-061 opens, **Then** the "Cases to handle" table uses the default filter **"Escalated to doctor"** (CLI-02); the doctor may switch filters to view other cases **of the mothers he is allowed to see (BR-010, D-96 proposed)**, read-only.
2. **Given** the doctor receives a high-priority notification (in the clinical web — ALR-03), **When** he opens the case, **Then** S-064 shows the profile, medical history, Report block, metric history with threshold line ("From visit" and "Doctor-assigned" data), latest visit and visit history; the header shows "Dr. [name]". Self-tracked metrics are not shown (CLI-01).
3. **Given** S-064 in the Doctor role, **Then** the "Escalate to doctor" and "Mark as viewed" buttons are not shown.
4. **Given** a case "Escalated to doctor", **When** the doctor clicks "Send guidance", **Then** the mother sees it on S-026 and the status does not change; **When** he clicks "Close case", **Then** the status → "Resolved"; the case's red flag is cleared (D-44).
5. **Given** a case that is **not** "Escalated to doctor", **When** the doctor opens it, **Then** the case-handling buttons are hidden / disabled for him (view only).

### US-3 (P2): Doctor adds / edits Doctor's instructions

**Journey.** As a `Doctor`, I want to `assign the mother a group-2 metric to monitor and prepare above-threshold guidance in advance`, so that `the mother knows how to measure and receives guidance immediately when a report is above threshold`.

**Acceptance scenarios**

1. **When** the doctor clicks "Edit" or uses the "Add / edit instruction" form, enters Metric to monitor, Note for the mother (how to measure, frequency), Above-threshold guidance (template and/or custom text), and clicks "Save instruction", **Then** the instruction is saved; the mother sees it on S-027 / S-025A; the "Above-threshold guidance" is shown on S-028 when the mother reports an above-threshold value.
2. **Given** no above-threshold guidance is entered, **Then** S-028 uses the hospital's default template (D-24).

### US-4 (P1): An escalated case reaches a doctor who is present

**Journey.** As a `Nurse`, I want `an escalated case to reach a doctor who is present, without choosing the doctor myself`, so that `no case waits for a doctor who is away, and I do not have to remember which doctor looks after which mother`.

**Acceptance scenarios** (D-97, proposed)

1. **Given** the mother's active responsible doctor is Available, **When** the nurse opens the escalation, **Then** she sees "Will be sent to: Dr. [responsible doctor]"; after she confirms, the case is assigned to that doctor and he is notified (`spec-ALR.md` FR-009).
2. **Given** the responsible doctor is Away and a doctor is on duty, **When** the nurse escalates, **Then** the case is assigned to the on-duty doctor, and his S-064 shows "Responsible doctor: Dr. [name] (Away)" (FR-027).
3. **Given** the availability of the responsible doctor cannot be determined, **When** the nurse escalates, **Then** the case is assigned to the responsible doctor and the nurse sees a warning "Doctor availability unknown".
4. **Given** the mother has no active responsible doctor, or the responsible doctor is Away and nobody is on duty, **When** the nurse escalates, **Then** the case still becomes "Escalated to doctor", has no single assigned doctor, is visible to every doctor account, and the nurse sees "No doctor available: the case is visible to all doctors".
5. **Given** a case was assigned to the on-duty doctor and the responsible doctor becomes Available again, **Then** the case stays with the on-duty doctor until it is closed; the responsible doctor can view it (his mother) read-only.

### US-5 (P1): A new case reaches one nurse at once

**Journey.** As a `Nurse`, I want `each new case to be given to one nurse as soon as it arrives`, so that `nurses do not race for a case, and nobody assumes that someone else has taken it`.

**Acceptance scenarios** (D-167, proposed; the minutes are the team draft of RESPONSE_RULE, Pending SME)

1. **Given** two nurses are present with 1 and 3 open cases, **When** a mother's report creates a case, **Then** the case is assigned to the nurse with 1 open case, her name shows on the case in every list, and the other nurse can open it read-only.
2. **Given** a nurse who is present holds an open case of the same mother, **When** the mother's new report creates a case, **Then** the new case is assigned to that nurse.
3. **Given** an Urgent case was assigned to a nurse, **When** 5 minutes (`take_within_min`) pass without "Acknowledge" or any action, **Then** the case is assigned to another nurse present, and the move shows in the case history.
4. **Given** the case is still not acknowledged 10 minutes (`act_within_min`) after it was created, **Then** it is assigned to the head nurse present; when no head nurse is present (the night shift), the doctor on duty sees it in his banner and may take it over (BR-020).
5. **Given** a nurse holds open cases, **When** she clicks "End shift" without a handover note for each of them, **Then** she is asked for the notes; once they are written, her cases are assigned to the nurses present and the next nurse sees the note on the case.

### US-6 (P2): The ward sees who works which shift

**Journey.** As a `Nurse`, a head nurse or a `Doctor`, I want `to see who works which shift this week and who is working now`, so that `I know whom to call and whom a case can reach` (Hải Anh's question, 20/12/2026).

**Acceptance scenarios** (D-168, proposed; the shifts are seed data, §10 Q30)

1. **Given** the nurses' shifts in Staff Shift, **When** any staff member opens "Roster", **Then** a grid of the current week (Monday – Sunday) × the shifts (start – end) lists in each cell the nurses who work that shift on that weekday, the head nurse marked and today's column highlighted; a night shift that ends after midnight is listed under the weekday it starts.
2. **Given** it is during a shift, **Then** the "Working now" panel lists each nurse on shift with her state — Present, Away since HH:MM, Not started (with how late, past the grace of BR-027), or Ended her shift — and her open cases against her cap ("3/8"), and names the doctor on duty (or says there is none).
3. **Given** the roster page is open, **Then** it shows no mother's data and nothing on it changes the roster or anyone's state.

### US-7 (P1): A nurse is given cases only once she has started her shift

**Journey.** As a `Nurse`, I want `to tell the system when I start my shift`, so that `no case is given to me before I am there, and a colleague who did not come does not hold cases that nobody looks at` (Hải Anh's question, 20/12/2026).

**Acceptance scenarios** (D-168, proposed; the grace is a team draft, Pending SME — §10 Q36)

*(D-169, proposed:)* the start of shift is recorded at the nurse's first request in the clinical web (FR-044); in the scenarios below "clicks 'Start shift'" reads "opens the clinical web", scenario 3 no longer applies, a nurse who has not started is not blocked (scenario 5) because her first action starts her shift, and the grace is 10 min. Before she starts, a case that is not Urgent may be given to her when no nurse is present (BR-023).

1. **Given** a nurse's shift started at 07:00 and she has not started it, **When** a case is created, **Then** it is not assigned to her, and she is not chosen as a backup (BR-024 (a)); her header shows "Start shift" with a one-line notice.
2. **Given** that nurse, **When** she clicks "Start shift", **Then** she is present from that time, the header shows "On shift until 19:00", and the next new case can be assigned to her (BR-023).
3. **Given** she has started her shift, **When** "Start shift" is sent again, **Then** it is refused (409); a nurse whose shift has not started (403) or a doctor (403) cannot start a shift.
4. **Given** a nurse on shift holds an open case and has not started her shift 15 minutes (`checkin_grace_min`) after her shift began, **When** a page reads the case, **Then** the case is assigned once to a nurse present (reason "Absent"), and the head nurse present sees in her banner and on the roster page that this nurse has not started her shift.
5. **Given** a nurse has not started her shift, **Then** she can open cases but cannot act on them, mark herself Away or end her shift; **Given** she ended her shift, **Then** "Start shift" is not offered again until her next shift.

### Edge cases

- The mother has no active responsible doctor (her Patient Assignment has ended) when the nurse clicks "Escalate to doctor" — resolved by BR-011 / US-4 scenario 4 (D-97, proposed): the case is visible to every doctor account and the nurse is warned.
- The nurse cannot reach the mother to verify (Figure 5 "Nurse calls/chats to verify") — `[NEEDS CLARIFICATION]`; S-064 has no call button.
- A nurse and a doctor act on the same case at the same time — `[NEEDS CLARIFICATION: not addressed by any source]`. Minimum: the later action must check the current status per D-43 (status never moves backwards).
- A doctor opens a case that is not "Escalated to doctor" (e.g. by switching the filter) — view only; no handling button is available to him (CLI-02, D-43 as revised).
- No nurse is present when a case is created (a gap in the roster, or every nurse Away) — D-167 (proposed): the case has no holder, the head nurse or the doctor on duty answers for it (BR-018), any nurse on shift may take it, and the system assigns it as soon as a nurse is present (BR-023). *(D-168, proposed:)* this is also the case at the start of a shift until the first nurse clicks "Start shift", and on the live demo until the demo nurse does; a nurse who has not started her shift cannot take it.
- No doctor account exists for the demo — resolved (D-68, DM-10): doctor accounts and responsible-doctor assignments are seed data.

## 4. Flows (mandatory)

### 4.1 Usage flow

**(a) Original DBIZ2 flows** — from the Doctor and Nurse usage flows (`docs/architecture/usage-flow.md`), alert-handling part only.

```mermaid
flowchart TD
    S(["Start"]) --> LH["Land homepage"] --> VPL["View Patient List"] --> ARA{"Any Risk or Alert?"}
    ARA -- no --> VPL
    ARA -- yes --> SP["Select Patient"] --> VPS["View Patient Snapshot Panel"] --> RRA["Review Risk Alerts"]
    RRA --> SEV{"Is patients' conditions severe?"}
    SEV -- no --> CCN["Create Care Note or Recommendation"] --> E(["End"])
    SEV -- yes --> OSM["Open Smart Messaging Hub"] --> NCT["Notify Care Team, Doctors and Nurses"] --> DCI["Decide Clinical Intervention"] --> UPS["Update Patient Status"] --> E
```

```mermaid
flowchart TD
    S(["Start"]) --> OMA["Open Manage Alert"] --> VAL["View Alert List"] --> SA["Select Alert"] --> TAA["Take Action or Acknowledge"] --> E(["End"])
```

**(b) MVP flow from the wireframe** — **not a DBIZ2 diagram**; drawn from S-061, S-064 and D-29, D-37, D-43, D-44.

```mermaid
flowchart TD
    Q["S-061 Cases to handle (3 case sources, 4 status filters)"] -->|"View report"| P["S-064 Mother quick profile + case Report block"]
    P --> R{"Signed-in role"}
    R -- "Nurse" --> N["Mark as viewed / Send guidance (no status change)"]
    N --> D{"Doctor needed?"}
    D -- "Yes" --> ESC["Escalate to doctor: status Escalated to doctor + high-priority notification (ALR FR-009) to the receiving doctor chosen by the system (FR-026)"]
    D -- "No" --> C1["Close case: Resolved (D-37)"]
    R -- "Doctor" --> B["Escalated cases (default filter): view case, Send guidance, Add / edit instruction"]
    ESC --> B
    B --> C2["Close case: Resolved, clear red flag (D-44)"]
```

### 4.2 Sequence for the main flow

Source: DBIZ2 `Schematic2`, Figure 5 (image46.png, "Process Medical Alerts") and Figure 8 (image39.png, "Access Patient Dashboard").

#### Figure 5 — Process Medical Alerts

```mermaid
sequenceDiagram
    actor Mom as Pregnant Mom
    participant SYS as System (Mother&Baby 360)
    participant ADS as AlertDispatchService
    participant CWN as ClinicianWebUI (Nurse session)
    participant NGW as NotificationGateway
    participant CWD as ClinicianWebUI (Doctor session)

    Note over SYS: TRIGGER: System detects abnormal RPM metrics (e.g., BP > 140/90)
    SYS->>ADS: Dispatch alert
    ADS->>CWN: Send Notification: "RED ALERT - Patient Nguyen Van A"
    CWN->>SYS: Open Dashboard & View Detailed Profile
    SYS-->>CWN: Return: Measurement History, RPM Charts, Contact Info
    Note over CWN,Mom: Nurse calls/chats to verify with Mom — Call to verify symptoms (Triage Check), out-of-band (no system message)
    Note over CWN,Mom: Confirm: "I feel dizzy / lightheaded" — Mom's answer on the same call, out-of-band (DBIZ2: Mom → Nurse)
    Note over CWN: TRIAGE DECISION
    alt CASE 1: Critical Case (Requires Doctor)
        CWN->>SYS: Input Clinical Notes
        CWN->>SYS: Click "ESCALATE TO DOCTOR"
        SYS->>SYS: Update Status: "Escalated"
        SYS->>ADS: Dispatch high-priority alert
        ADS->>NGW: PUSH ALERT: "Urgent Intervention Required - Severe Case"
        NGW->>CWD: PUSH ALERT: "Urgent Intervention Required - Severe Case"
        CWD-->>SYS: Acknowledge Receipt
        SYS-->>CWN: Notify: "Escalation Successful"
    else CASE 2: False Alarm / Mild Case
        CWN->>SYS: Log Medical Advice provided
        CWN->>SYS: Click "RESOLVE ALERT" (Close Ticket)
        SYS-->>CWN: Ticket Closed.
    end
```

#### Figure 8 — Access Patient Dashboard

```mermaid
sequenceDiagram
    participant Dash as ClinicianWebUI (Patient Dashboard)
    participant API as Backend API
    participant DB as Database

    Note over Dash,DB: SCENARIO: ACCESS DASHBOARD & HANDLE ESCALATION
    Note over Dash: USE CASE: MONITOR PATIENT DATA
    Note over Dash: Clinician (Doctor or Nurse) selects Patient "Nguyen Thi A" (Status: Escalated)
    Dash->>API: GET /api/patient/360-view?id=123
    par Parallel Data Fetching
        API->>DB: Query RPM History (BP, Glucose Charts)
        API->>DB: Query Latest Risk Alerts
        API->>DB: Query Current Escalation Ticket
    end
    DB-->>API: Return Consolidated Data
    API-->>Dash: Return JSON Data + Permissions Info
    Note over Dash: Display Graphs, Logs & Alert Banner
    Note over Dash: EXTENSION: REVIEW ESCALATED CASE
    alt If User == NURSE (View Only)
        Dash->>Dash: Disable "Medical Intervention" Buttons
        Note over Dash: Nurse views Alert Details only
        Note over Dash: Nurse cannot clear the Red Flag
    else If User == DOCTOR (Authorized)
        Dash->>Dash: Enable "Resolve Risk" & "Prescribe" Buttons
        Note over Dash: Doctor analyzes RPM Trends vs. Thresholds
        Note over Dash: Doctor clicks "CONFIRM INTERVENTION" (e.g., Adjust Meds)
        Dash->>API: POST /api/escalation/resolve
        API->>DB: Update Ticket Status: "RESOLVED"
        API->>DB: Log Doctor's Action (Audit Trail)
        Note over Dash: Show Success: "Plan Updated & Alert Cleared"
    end
```

**Participants (guide §5.4 "participants must be parts of the system, not job titles").** In DBIZ2 Figure 5 the lifelines "Nurse (Triage)" and "Doctor (Specialist)" are people; here they are replaced by the software they use: `ClinicianWebUI (Nurse session)` and `ClinicianWebUI (Doctor session)`. The DBIZ2 message labels are kept word for word. Added by the team (not in DBIZ2): the dispatch hops `System → AlertDispatchService → ClinicianWebUI` and `AlertDispatchService → NotificationGateway → ClinicianWebUI (Doctor session)`; the DBIZ2 arrows "Nurse → Mom: Call to verify symptoms" and "Mom → Nurse: Confirm: …" are written as notes because the call is made outside the system. In Figure 8 the lifeline "User (Doctor or Nurse)" is removed; the user's actions are written as notes on `ClinicianWebUI (Patient Dashboard)`. These changes were made after the diagram check of 17/09/2026 and need to be re-checked (see the completion checklist).

**Mapping from the DBIZ2 diagrams to the MVP** (the DBIZ2 flow and message labels are not modified; only the participants, see above):

| DBIZ2 | MVP | Basis |
|---|---|---|
| Figure 5 trigger "System detects abnormal RPM metrics" (device) | Cases are created only by the mother: a report on S-025A (above threshold or with symptoms) or the chatbot when the mother taps "Connect to nurse". No device trigger | D-07, D-11, D-19, D-34; Hardware Device Auto-Sync = Won't |
| "ESCALATE TO DOCTOR" → Status "Escalated" | "Escalate to doctor" → "Escalated to doctor" + high-priority notification | D-18, D-29; ALR FR-009 |
| "PUSH ALERT" via NotificationGateway | Notification shown inside the clinical web (S-061 "Notifications" / S-059); no push, no SMS | ALR-03 |
| "RESOLVE ALERT" (Close Ticket) by the nurse | "Close case" → "Resolved"; nurse only for cases not escalated to a doctor | D-37 |
| "Nurse cannot clear the Red Flag"; doctor "Resolve Risk" | Red flag = case "Escalated to doctor"; only the doctor closes it | D-44 |
| "Prescribe", "Adjust Meds" | Not in the MVP | Out of scope §1 |
| "Nurse calls/chats to verify" | No call / message button on S-064; FR-023 Won't | CLI-05; §10 Q8 |

#### Figure 9 — Provide Consultation (use case in the MVP; the DBIZ2 diagram is reference only)

DBIZ2 Figure 9 shows video consultation + e-prescribing (Twilio/Zoom, SOAP note, drug-interaction check). START CALL / Call are not on S-061 or S-064. The diagram is not transcribed here because video consultation and e-prescribing are not built.

**"Provide Consultation" in the MVP (D-58).** The MVP scope lists "Provide Consultation" as a supporting Doctor function. In the MVP the doctor provides consultation **in writing**, with the existing functions only: "Send guidance to the mother" (FR-024, shown to the mother on S-026) and "Doctor's instructions" with above-threshold guidance (FR-025, shown on S-027 / S-028), both on S-064. No new screen or FR is added; video call and e-prescribing stay out of scope.

## 5. Functional requirements (mandatory)

| FR ID | DBIZ2 Subfunction ID | Requirement (system MUST ...) | Actor | Priority | Screen |
|---|---|---|---|---|---|
| FR-001 | F-055 | The system MUST load the alert dashboard specifically designed for clinicians. — MVP: opens S-061 "Cases to handle"; the header shows role + name (D-28). | Nurse / Doctor | Should | S-061 |
| FR-002 | F-056 | The system MUST display a list of alerts assigned to the logged-in clinician. — MVP: "Cases to handle" table with columns Mother, Gestational age, Case source (Metric report / Symptom / Chatbot), Content (for a chatbot case: the mother's question), Value + threshold label, Submitted at (`dd/mm/yyyy · HH:mm`), Status, "View report"; filter by the 4 statuses + "All"; sort: Nurse "Priority" (default) or "Newest", Doctor "Newest" (D-104, proposed); a "Waiting" column for the Nurse. **Default filter for the Doctor: "Escalated to doctor"** (CLI-02); **for the Nurse: "Not viewed"** (D-102, proposed; §10 Q5). **Visibility (D-96, proposed):** the nurse sees all cases; a doctor sees cases per BR-010 (his own mothers; an on-duty doctor also the mothers of an Away responsible doctor). | Nurse / Doctor | Should | S-061 |
| FR-003 | F-057 | The system MUST display detailed information for a clinician-selected alert. — MVP: the "Report BC-…" block on S-064 (metric, value, threshold label, measurement time, source, symptoms, mother's note, status). For a chatbot case: the mother's question + source "Chatbot", no value / threshold / symptoms, **and the whole conversation of that question** (every Chat Message with the same `conversation_id`, in time order, the escalated question highlighted) so that the mother does not have to repeat herself (PRD §4 "Seamless Handover", D-78). | Nurse / Doctor | Should | S-064 |
| FR-004 | F-058 | The system MUST allow the clinician to acknowledge an alert and record a handling/intervention note. — MVP: "Mark as viewed" (= `spec-ALR.md` FR-004; X-02: ALR defines the status, this FR is the action). Per-case handling note: the wireframe draws no separate field; content sent to the mother goes through FR-024 `[NEEDS CLARIFICATION: is an internal per-case note needed — §10 Q12]`. | Nurse (D-43 as revised) | Should | S-064 |
| FR-005 | F-059 | The system MUST update the status of a health alert and notify relevant stakeholders (clinicians, nurses, or patients). — MVP: status changes per D-43 (recorded in `status_history`); notify the doctor on escalation inside the clinical web (`spec-ALR.md` FR-009), notify the mother on a status change / new response (`spec-ALR.md` FR-018, D-48). | System | Should | S-064 → S-026, S-009 |
| FR-006 | F-060 | The system MUST load the patient monitoring module for continuous health tracking and alert supervision. — MVP: opens S-064 from "View report ›". | Nurse / Doctor | Should | S-064 |
| FR-007 | F-061 | The system MUST retrieve and display the selected patient's profile information for monitoring and review. — MVP: name, medical record number, gestational week, due date, latest visit; obstetric history (PARA), blood type, allergies (D-42). | System | Should | S-064 |
| FR-008 | F-062 | The system MUST display patient health metrics in graphical and chart-based formats for trend analysis. — MVP: "Metric history" (metric selectable) with a threshold line per `spec-ALR.md` BR-004 (blood pressure systolic ≥ 140 or diastolic ≥ 90 mmHg — D-14; blood glucose, urine protein — D-15), data distinguished by source label (D-10) — only "From visit" and "Doctor-assigned" data; fetal heart rate from visits with the 110–160 bpm reference range (display only, no label — D-12). The mother's self-tracked metrics (group 1) are **not** shown to clinical staff (CLI-01). | Nurse / Doctor | Should | S-064 |
| FR-009 | F-063 | The system MUST display a list of risk alerts associated with the selected patient. — MVP: S-064 shows only the block of the open case. `[NEEDS CLARIFICATION: is a list of all the mother's cases needed on S-064 — §10 Q13]` | Nurse / Doctor | Should | S-064 |
| FR-010 | F-064 | The system MUST allow clinicians to view the patient's medical history, clinical notes, and prior observations. — MVP: "Visit `dd/mm/yyyy`" (blood pressure, fetal heart rate, weight, blood glucose) and "Visit history" (date, visit type, conclusion) — entity Visit (D-42). | Nurse / Doctor | Should | S-064 |
| FR-011 | F-065 | The system MUST record clinician observations or update the follow-up status for a patient case. — Not built: the "Quick notes" panel is not in the MVP (CLI-03); case follow-up status is covered by FR-005 / FR-016, content for the mother by FR-024. | Nurse / Doctor | **Won't (CLI-03)** | — |
| FR-012 | F-066 | The system MUST load the alert management module for reviewing and handling patient alert cases. | — (DBIZ2 lists Admin; D-49) | **Won't (D-49)** — the Admin actor is a DBIZ2 labelling error; the function is covered by FR-001 | — |
| FR-013 | F-067 | The system MUST display a list of alert cases associated with the patient. — MVP: as FR-009. | Nurse / Doctor | Should | S-064 |
| FR-014 | F-068 | The system MUST retrieve and display detailed alert cases for the selected patient. — MVP: data of the Report block (Case + Metric Report + Health Metric Record — D-41). | System | Should | S-064 |
| FR-015 | F-069 | The system MUST display detailed information of a specific alert case, including metrics and history. — MVP: Report block + Metric history for that metric. | Nurse / Doctor | Should | S-064 |
| FR-016 | F-070 | The system MUST update the outcome or resolution status of an alert case. — MVP: "Close case" → "Resolved" (permissions per D-37: nurse — cases not escalated; doctor — escalated cases). For the doctor this is the MVP function "Update Patient Status" (CLI-04, D-44). | Nurse / Doctor | Should | S-064 |
| FR-017 | F-071 | The system MUST close a reviewed alert case or schedule a follow-up action if required. — MVP: "Close case". Scheduling a follow-up visit / further monitoring: not drawn; appointments belong to the TCI app (`spec-APT.md`) `[NEEDS CLARIFICATION]`. | Nurse / Doctor | Should | S-064 |
| FR-018 | F-098 | The system MUST allow the nurse to classify an alert as a false alarm (e.g., loose sensor, artifact) and archive it without disturbing the doctor. — Not built: there are no devices (Hardware Device Auto-Sync = Won't, D-07), so there is no "false alarm" label; the nurse closes a case not escalated to a doctor with FR-016. | Nurse | **Won't (CLI-05)** | — |
| FR-019 | F-099 | The system MUST flag a verified high-risk alert and immediately route it to the assigned obstetrician for urgent review. — MVP: "Escalate to doctor" (= `spec-ALR.md` FR-009; X-02: ALR defines the status and notification, this FR is the action); the case shows a red flag (D-44); the doctor is notified inside the clinical web (ALR-03). The "assigned obstetrician" is the mother's active responsible doctor in Patient Assignment (D-68); when that doctor is Away, the receiving doctor is the on-duty doctor, resolved by FR-026 (D-97, proposed). | Nurse | Should | S-064, S-061 |
| FR-020 | F-128 | The system MUST display a list of alerts that are pending review or action. — MVP: "Not viewed" filter (= `spec-ALR.md` FR-008). | Nurse / Doctor | Should | S-061 |
| FR-021 | F-129 | The system MUST mark an alert case as resolved and close it. — MVP: as FR-016. | Nurse / Doctor | Should | S-064 |
| FR-022 | F-130 | The system MUST send a notification to the assigned doctor when an alert case is resolved. — Not built: not in MVP v8 and not drawn; a closed case is visible in the "Resolved" filter of S-061. | System | **Won't (CLI-05)** | — |
| FR-023 | F-138 | The system MUST display the patient's phone number and emergency contact details for immediate verification calls. — Not built: the MVP has no calls from the clinical web and S-064 has no phone number / Call button. | Nurse | **Won't (CLI-05)** | — |
| FR-024 | — (new) | The system MUST let a nurse or doctor send guidance to the mother for a case by choosing a guidance template and/or writing / editing text (≤ 1000 characters — D-46); the mother sees it on S-026 as "Response from …"; sending guidance does **not** change the case status (D-37). Doctor: on cases "Escalated to doctor" (CLI-02). Same behaviour as `spec-ALR.md` FR-016 (X-02: ALR defines the Staff Response data, this FR is the action). | Nurse / Doctor | Should | S-064 → S-026 |
| FR-025 | — (new) | The system MUST let a doctor add or edit a "Doctor's instructions" entry (Watch-Flag) for a group-2 metric: metric to monitor, note for the mother (how to measure, frequency), "Above-threshold guidance" (template and/or custom text ≤ 1000 characters — D-46); nurses can only view. | Doctor | Should | S-064 → S-027, S-025A, S-028 |
| FR-026 | — (new) | The system MUST, when a nurse escalates a case, resolve the **receiving doctor** by BR-011 (the active responsible doctor if Available; otherwise the on-duty doctor; otherwise the fail-safe of BR-011), record him as the case's assigned doctor, and show the nurse "Will be sent to: Dr. …" before she confirms. The nurse does not choose the doctor (D-97, proposed). | System | Should | S-064 |
| FR-027 | — (new) | The system MUST show, on S-064 and in the doctor's case list, the mother's responsible doctor and whether he is Available or Away, so that an on-duty doctor knows whose mother he is covering (D-96, proposed). | Nurse / Doctor | Should | S-061, S-064 |
| FR-028 | — (new) | The system SHOULD let a nurse or doctor switch the clinical web interface between Vietnamese and English from the shared header and apply the saved browser preference to every clinical screen. Vietnamese remains the default when no supported preference is stored. User-authored and clinical free text is displayed as written, not machine-translated (D-110 proposed; extends D-79). | Nurse / Doctor | Should (D-110 proposed) | Shared clinical header |
| FR-029 | — (new) | The system MUST let a nurse on shift **take** a case ("Take case"): she becomes the one nurse who answers for it, and the case leaves the default list of every other nurse (BR-014). *(D-167, proposed: only for a case that nobody holds; the nurse a case is assigned to uses "Acknowledge", FR-039.)* | Nurse | Must | S-061, S-064 |
| FR-030 | — (new) | The system MUST let the head nurse assign an open case to a nurse on shift, or move it to another one, and show her the cases nobody took within the response target (BR-015). | Nurse (head nurse) | Must | S-064, S-061 |
| FR-031 | — (new) | The system MUST push open urgent cases to the staff member on every clinical-web page, by level, without her having to look for them (BR-016). | Nurse / Doctor | Must | all clinical-web pages |
| FR-032 | — (new) | The system MUST hold, for each level, how soon a case must be taken and how soon a taken case must move on, in the configuration table RESPONSE_RULE (BR-017), and show the head nurse the free cases past their take limit and the taken cases with no action past their limit. | System / Nurse | Must (D-130, proposed) | banner, S-061 |
| FR-033 | — (new) | The system MUST let the nurse who holds a case **hand it back** (it becomes free again), and MUST treat a case whose nurse is no longer on shift as free (BR-019). *(D-167, proposed: handing back, or the end of her shift, assigns the case to another nurse present — BR-019, BR-025.)* *(D-171, proposed: no "Hand back" button on the clinical web — a nurse gives a case on by "End shift" with a handover note, or the head nurse moves it; the server action stays for BR-019.)* | Nurse | Must (D-131, proposed) | S-064 |
| FR-034 | — (new) | The system MUST decide whether a nurse is on shift from her shifts in STAFF_SHIFT (weekdays, start and end time), not from a stored flag (BR-019). *(D-168, proposed: being on shift is not enough to be present or to act — she must also have started her shift, FR-044, BR-025.)* | System | Must (D-131, proposed) | sign-in, header, S-064 |
| FR-035 | — (new) | The system MUST name who answers for a free case (the head nurse on shift, otherwise the doctor on duty — BR-018), and MUST let the doctor on duty **take over** a free Urgent case that waited past its doctor limit, or any free Urgent case when no nurse is on shift (BR-020). *(D-167, proposed: "free" reads "not acknowledged", and a case that reached step (b) of BR-024 with no head nurse present is taken over the same way.)* | Nurse / Doctor | Must (D-131, proposed) | banner, S-061, S-064D |
| FR-036 | — (new) | The system MUST show, in the head nurse's assign form, each nurse's open cases by level and which nurse already holds another open case of the same mother, and on the case page the nurse who follows the mother (BR-022). | Nurse | Should (D-130, D-132, proposed) | S-064 |
| FR-037 | — (new) | The system MUST interrupt staff only for the levels RESPONSE_RULE marks as interrupting (today Urgent): the page title counts them and, once the staff member switches it on, a short sound plays when a new one arrives (BR-021). | Nurse / Doctor | Should (D-130, proposed) | all clinical-web pages |
| FR-038 | — (new) | The system MUST assign every new case, when it is created, to one nurse who is present, by BR-023 and BR-026, record the assignment in CASE_ASSIGNMENT, and show the nurse's name on the case in every list. *(D-169, proposed:)* with no nurse present, a case that is not Urgent goes to a nurse on the roster who has not started yet (BR-023), an Urgent case to the doctor on duty, reason "Doctor on duty". | System | Must (D-167, proposed) | S-061, S-064 |
| FR-039 | — (new) | The system MUST let the nurse a case is assigned to **acknowledge** it ("Acknowledge"); an Urgent case assigned to her opens a pop-up on every clinical-web page that closes only with "Acknowledge" (BR-024, BR-021). | Nurse | Must (D-167, proposed) | all clinical-web pages, S-064 |
| FR-040 | — (new) | The system MUST move a case that nobody acknowledged in time to a backup nurse, then to the head nurse, or make the doctor on duty answer for it, by BR-024; it works the move out when the case is read (no background job) and records each move in CASE_ASSIGNMENT. *(D-168, proposed: the same way it moves the open cases of a nurse who has not started her shift past the grace, BR-027.)* *(D-169, proposed:)* also a case acknowledged but not handled (guidance, escalation, closing) in time, the head nurse's own window, the system's reassignment ("Reassigned") and the doctor steps of an Urgent case ("Responsible doctor", "All doctors") — BR-024. | System | Must (D-167, proposed) | S-061, S-064, banner |
| FR-041 | — (new) | The system MUST let a nurse mark herself **Away** and back, and **end her shift** with a handover note for each open case she holds, and MUST assign her open cases to the nurses present when her shift ends (BR-025). *(D-168, proposed: Away and End shift only after she has started her shift; End shift also ends it.)* *(D-169, proposed:)* a nurse on shift who has not started is started by the action itself (FR-044); End shift is refused when no other nurse is present or on the roster now and none is on shift when her time on shift ends. | Nurse | Must (D-167, proposed) | header, S-064 |
| FR-042 | — (new) | The system SHOULD show on the case page every assignment of the case: to whom, when, why, when it was acknowledged, and the handover note. | Nurse / Doctor | Should (D-167, proposed) | S-064 |
| FR-043 | — (new) | The system SHOULD show every staff member a read-only **roster** page: a grid of the current week (Monday – Sunday) × the shifts of STAFF_SHIFT listing the nurses of each shift (the head nurse marked, today highlighted), and a "Working now" panel with each nurse on shift, her state (Present / Away since / Not started / Ended her shift), her open cases against `max_open_cases`, and the doctor on duty. It writes nothing and shows no mother's data; editing the roster is out of scope (§10 Q30). | Nurse / Doctor | Should (D-168, proposed) | `[NEEDS CLARIFICATION: Screen ID — §10 Q37]` |
| FR-044 | — (new) | The system MUST let a nurse whose shift has started **start her shift** ("Start shift", in the clinical header with a one-line notice until she does), record the time, and count her as present only from then on (BR-025); a nurse who has not started her shift past the grace is absent and her open cases move (BR-027). *(D-169, proposed — replaces the click:)* the system MUST record the start of shift itself at the nurse's first clinical-web request or action of her time on shift (not after she ended it); no "Start shift" button, and she is never refused for not having started. | Nurse | Must (D-168, proposed) | shared clinical header |
| FR-045 | — (new) | The system MUST let the doctor an Urgent case is given to (BR-023, reason "Doctor on duty" or "Responsible doctor") **pass it to another doctor** before he takes it over: it goes at once to the next doctor step of BR-024 (the mother's responsible doctor when available, else every doctor), with his name as `assigned_by`. | Doctor | Must (D-169, proposed) | S-064D |
| FR-046 | — (new) | The system MUST let the head nurse **give to another doctor** an escalated case that went to her because the doctor holding it did not answer in time (BR-028): one action, the doctor chosen by BR-028 (the doctor on duty, the backup doctor on duty, the responsible doctor, else every doctor), her name as `assigned_by`; the case page shows the minutes left before the system does it. | Nurse (head nurse) | Must (D-170, proposed) | S-064 |
| FR-047 | — (new) | The system SHOULD **remind** the staff member who holds a case, on the clinical-web page she has open, while she has not handled it (BR-029): every `take_within_min` of its level (RESPONSE_RULE) from the start of its current limit until `act_within_min`, as a pop-up for a level that interrupts (BR-021) and a small box otherwise; "Seen" closes it until the next one and a draft on the page is kept. It SHOULD also list on a nurse's **Notifications** page the cases given to her: by whom, why, when, "New" until she acknowledges it. | Nurse / Doctor | Should (D-171, proposed) | S-059, S-061, S-064 |

**Screen column (D-103, proposed):** `S-061` and `S-064` are the Nurse versions; the Doctor uses `S-061D` and `S-064D`. An FR that lists both roles is met on both versions.

FR-025 is placed in `CLI` because Doctor's instructions are created / edited on S-064 (for the Doctor: `S-064D`); `spec-HLT.md` only displays them. The Watch-Flag entity is defined in `spec-HLT.md` §6.

### 5.1 Input / Output contract

| FR ID | Input field | Type | Required | Output field | Type | Notes / validation |
|---|---|---|---|---|---|---|
| FR-001 | Navigation Request; Staff ID | EVENT; UUID | Yes | *(UI navigation target: S-061)* | — | Header label from `Staff.role` (D-28) |
| FR-002 | Staff ID; Status Filter; Sort | UUID; ENUM (All / Not viewed / Viewed / Escalated to doctor / Resolved); ENUM (Priority / Newest) | Yes; No; No | Case List | LIST of OBJECT (patient_name, gestational_week, case_source, content, value + unit, threshold_label, submitted_at, waiting_time, status) | "Priority": "Above threshold" + "Not viewed" first, then by waiting time, longest first (D-104). waiting_time = now − submitted_at, computed, not stored. Threshold label "Not assessed" for cases without a measured value (Symptom / Chatbot — `spec-ALR.md` BR-005) |
| FR-003 | Case ID | UUID | Yes | Case Detail; Conversation transcript (chatbot case only) | OBJECT; LIST of Chat Message (sender, text, sent_at) | Transcript = Case → `chat_message_id` → Chat Message → `conversation_id` → all its messages; no new column (D-78) |
| FR-004 | Case ID; Staff ID | UUID; UUID | Yes | Status = "Viewed" + status_history entry | ENUM; OBJECT | Status never moves backwards (D-43) |
| FR-005 | Case ID; New Status; Staff ID | UUID; ENUM (4 statuses, D-18); UUID | Yes | Status Updated; Notifications | CONFIRMATION; CONFIRMATION | "Viewed" recorded automatically when skipped (D-43); notifications: ALR FR-009 (doctor), ALR FR-018 (mother) |
| FR-006 | Case ID | UUID | Yes | *(UI navigation target: S-064)* | — | — |
| FR-007 | Patient ID | UUID | Yes | Patient Profile | OBJECT (name, record_code, gestational_week, EDD, last_visit_date, PARA, blood_type, allergies) | Medical history: Patient Clinical Profile (D-42) |
| FR-008 | Patient ID; Metric; Date Range | UUID; ENUM (group 2 + fetal heart rate); DATE × 2 | Yes | Metric Series + Threshold Line | LIST of Health Metric Record (source From visit / Doctor-assigned only); OBJECT (Threshold Rule — D-52) | Source label mandatory (D-10); no Self-entered data (CLI-01) |
| FR-009 | Patient ID | UUID | Yes | Case List of patient | LIST | §10 Q13 |
| FR-010 | Patient ID | UUID | Yes | Visit List + latest Visit metrics | LIST of Visit; LIST of Health Metric Record | D-42 |
| FR-011 | — | — | — | — | — | **Won't (CLI-03)** |
| FR-012 | — | — | — | — | — | **Won't (D-49)** |
| FR-013 | Patient ID | UUID | Yes | Case List of patient | LIST | as FR-009 |
| FR-014 | Case ID | UUID | Yes | Case + Metric Report + Health Metric Record | OBJECT | D-41 |
| FR-015 | Case ID | UUID | Yes | Case Detail + metric history | OBJECT | — |
| FR-016 | Case ID; Staff ID | UUID; UUID | Yes | Status = "Resolved"; closed_at; closed_by | ENUM; DATETIME; UUID | Nurse: only cases not "Escalated to doctor" (D-37) |
| FR-017 | Case ID; Action | UUID; ENUM (Close case) | Yes | Status = "Resolved" | ENUM | "Schedule follow-up" `[NEEDS CLARIFICATION]` |
| FR-018 | — | — | — | — | — | **Won't (CLI-05)** — use FR-016 |
| FR-019 | Case ID; Staff ID (Nurse); Receiving Doctor ID (from FR-026; empty in the fail-safe case of BR-011) | UUID; UUID; UUID | Case, Staff: Yes; Receiving Doctor: No | Status = "Escalated to doctor"; High-priority Notification | ENUM; CONFIRMATION | = ALR FR-009; responsible doctor = active Patient Assignment (D-68), receiving doctor per BR-011; the notification is not stored (DM-32) — the receiving doctor sees it on S-059 with the escalating nurse and the time, read from Case Status History (D-109) |
| FR-020 | Status Filter = "Not viewed" | ENUM | Yes | Case List | LIST | = ALR FR-008 |
| FR-021 | Case ID; Staff ID | UUID; UUID | Yes | Status = "Resolved" | ENUM | as FR-016 |
| FR-022 | — | — | — | — | — | **Won't (CLI-05)** |
| FR-023 | — | — | — | — | — | **Won't (CLI-05)** |
| FR-024 | Case ID; Template ID; Custom Text; Staff ID | UUID; UUID; TEXT (≤ 1000); UUID | Case, Staff: Yes; at least one of Template ID / Custom Text | Staff Response saved | UUID | No status change (D-37); entity Staff Response (`spec-ALR.md` §6) |
| FR-025 | Patient ID; Metric; Note; Template ID; Custom Text; Doctor ID; Visit ID | UUID; ENUM (group 2); TEXT; UUID; TEXT (≤ 1000); UUID; UUID (`spec-HLT.md` §10 Q19) | Patient, Metric, Doctor: Yes; others No | Watch-Flag saved | UUID | Doctor only (D-29); no guidance → S-028 uses the default template (D-24) |
| FR-026 | Case ID; Patient ID | UUID; UUID | Yes | Receiving Doctor ID (or none); routing result | UUID; ENUM (Responsible doctor / On-duty doctor / Responsible doctor, availability unknown / All doctors) | The nurse sees the result before she confirms; only the Receiving Doctor ID is stored, as the case's assigned doctor (`spec-ALR.md` §6); no new column for the routing result |
| FR-027 | Patient ID | UUID | Yes | Responsible Doctor name; Availability | VARCHAR(100); ENUM (Available / Away) | Read from Patient Assignment and Staff; display only |
| FR-028 | Language selection | ENUM (vi / en) | Yes | Browser language preference; localized clinical page | First-party cookie; HTML language tag | Allow only vi / en; default vi; no database row; applies across nurse and doctor screens. User-authored and clinical free text remains unchanged (D-110 proposed) |
| FR-029 | Case ID; Staff ID (Nurse) | UUID; UUID | Yes | `claimed_by` = Staff ID, `claimed_at` = now; status "Viewed" (with its history row) | UUID; DATETIME | Refused (HTTP 403) off shift; refused (409) when another nurse holds the case. The first nurse action on a free case (escalate, guidance, close) takes it too. |
| FR-030 | Case ID; Staff ID (head nurse); Nurse ID | UUID; UUID; UUID | Yes | `claimed_by` = Nurse ID, `claimed_at` = now; status unchanged | UUID; DATETIME | 403 when the sender is not the head nurse; 422 when the nurse is not on shift; 409 on a Resolved case |
| FR-031 | Staff ID | UUID | Yes | Banner: free cases by level (nurse), plus free cases past the take limit of their level and taken cases with no action past their limit (head nurse, FR-032), or urgent cases escalated to him (doctor) | LIST | The list pages reload every 60 s. Not on "Measures" (no mother names there). |
| FR-032 | Level (ENUM: Urgent / High / Routine) | ENUM | Yes | take_within_min, act_within_min, doctor_after_min, interrupts | INT; INT; INT (Optional); BOOLEAN | Read from RESPONSE_RULE; every row Pending SME (§10 Q29). "No action" = no guidance, escalation or closing since the case was taken. |
| FR-033 | Case ID; Staff ID (the nurse who holds it) | UUID; UUID | Yes | `claimed_by` and `claimed_at` emptied; status unchanged | — | 403 when she does not hold it; 409 on a Resolved case. A case whose nurse is off shift is shown "Free (her shift ended)". |
| FR-034 | Staff ID; now | UUID; DATETIME | Yes | On shift (yes / no); shift times | BOOLEAN; TEXT | A shift whose end is before its start runs past midnight. Doctors keep STAFF.`on_duty` (D-97). |
| FR-035 | Case ID; Staff ID (Doctor, on duty) | UUID; UUID | Yes | Status "Escalated to doctor" (with the skipped "Viewed" step), `assigned_doctor_id` = Staff ID | UUID | 403 unless he is the doctor on duty and the case is free, Urgent and past `doctor_after_min` (or no nurse is on shift); history rows carry his name and role Doctor. |
| FR-036 | Case ID | UUID | Yes | For each nurse on shift: open cases by level; whether she holds another open case of this mother | LIST | Display only; the head nurse still chooses (BR-015). |
| FR-037 | Staff ID | UUID | Yes | Page title "(n)"; sound when n grows | — | The sound is off until the staff member switches it on (browsers block sound before a click); the choice stays in her browser only. |
| FR-038 | Case ID; now | UUID; DATETIME | Yes | `claimed_by` and `claimed_at` = the chosen nurse and now (both empty when no nurse is present); one CASE_ASSIGNMENT row, reason "New case" | UUID; DATETIME | Run by ALR FR-021 in the same transaction as the case. |
| FR-039 | Case ID; Staff ID (the nurse it is assigned to) | UUID; UUID | Yes | CASE_ASSIGNMENT.`acknowledged_at` = now; status "Viewed" with its history row when the case was "Not viewed" | DATETIME | 403 when the case is not assigned to her; 409 on an escalated or resolved case. |
| FR-040 | Case ID; now | UUID; DATETIME | Yes | `claimed_by` and `claimed_at` of the new holder; one CASE_ASSIGNMENT row, reason "Late" (BR-024) or "Absent" (BR-027, D-168 proposed) | UUID; DATETIME | Nothing is written when no move is due; reading the case twice writes the move once. |
| FR-041 | Staff ID; Action (ENUM: Away / Back / End shift); for End shift, for each open case she holds: current status, what was done, what is next | UUID; ENUM; VARCHAR(500) ×3 | Yes (the three notes: for End shift) | STAFF_PRESENCE row; for End shift, one CASE_ASSIGNMENT row per open case (reason "Shift end", with the note) | — | 422 when a note is missing for an open case; 403 for a doctor. *(D-168, proposed:)* 409 before she has started her shift; End shift also closes her "On" row. |
| FR-042 | Case ID | UUID | Yes | CASE_ASSIGNMENT rows of the case, oldest first | LIST | Display only. |
| FR-043 | Staff ID; now | UUID; DATETIME | Yes | Week grid: for each weekday × shift (start – end), the nurses (full_name, is_head_nurse); "Working now": for each nurse on shift, state (ENUM: Present / Away / Not started / Ended), since (DATETIME), minutes late (INT; Not started past the grace only), open cases (INT), max_open_cases (INT); the doctor on duty (full_name, or none) | LIST of OBJECT; LIST of OBJECT; TEXT | Read from STAFF, STAFF_SHIFT, STAFF_PRESENCE and the open cases; nothing is written. Every staff member (D-168); 403 for an `{id}` that is not the session's (D-107). Open cases = Not viewed + Viewed (BR-026). |
| FR-044 | Staff ID (Nurse); now | UUID; DATETIME | Yes | STAFF_PRESENCE row: status "On", since = now, until = the end of her time on shift (BR-025) | — | 403 for a doctor or a nurse whose shift has not started; 409 when she has already started this shift or has ended it. *(D-169:)* written by the system at her first request or action; no input from her. |
| FR-045 | Case ID; Staff ID (the doctor it is given to) | UUID; UUID | Yes | One CASE_ASSIGNMENT row: reason "Responsible doctor" (staff = that doctor) or "All doctors" (no staff), `assigned_by` = him | — | Refused (403) when the case is not given to him, (409) when it is escalated or resolved. |
| FR-046 | Case ID; Staff ID (the head nurse) | UUID; UUID | Yes | One CASE_ASSIGNMENT row: reason "Doctor on duty", "Backup doctor", "Responsible doctor" (staff = that doctor) or "All doctors" (no staff), `assigned_by` = her; CARE_CASE.`assigned_doctor_id` = that doctor (empty for every doctor) | — | Refused (403) when she is not a head nurse or the case did not go to her by BR-028, (409) when it is no longer escalated or no longer waiting for her. |
| FR-047 | Staff ID; now | UUID; DATETIME | Yes | For each case she holds and has not handled: case ID, level, the start of its current limit, `take_within_min`, `act_within_min`, `interrupts` (RESPONSE_RULE); for a nurse, her CASE_ASSIGNMENT rows of open cases, newest first, with who assigned it, the reason and `acknowledged_at` | LIST | Display only; nothing stored. |

### 5.2 Business rules

| Rule ID | Rule | Why it exists |
|---|---|---|
| BR-001 | A nurse can view a case escalated to a doctor but **cannot** close it (cannot clear the red flag). Only a doctor closes a case that is "Escalated to doctor" and adds / edits Doctor's instructions. A nurse may "Close case" for a case **not** escalated to a doctor, except a must-escalate case (BR-012). | Figure 8 `alt` ("Nurse cannot clear the Red Flag"); adjusted per D-37, D-44; MVP v8 (nurse "either closes it with guidance or escalates it to the Doctor"). |
| BR-002 | One single status set: Not viewed → Viewed → (Escalated to doctor, optional) → Resolved, with the same names on the mother's side and the clinical staff side. Status only moves forward. If "Viewed" is skipped, the system records that step automatically; every change is recorded in `status_history` (status, time, changed by, role). | D-18, D-43. |
| BR-003 | "Escalate to doctor": case → "Escalated to doctor" and the system sends a high-priority notification to the **responsible doctor's** account inside the clinical web (`spec-ALR.md` FR-009; no push / SMS — ALR-03). The button is not shown to doctors. | D-29; wireframe S-061, S-064. |
| BR-004 | Role-based permission table — see the table below. The doctor handles cases "Escalated to doctor"; other cases are view-only for him (CLI-02). | D-29, D-37, D-43 (as revised). |
| BR-005 | The role label in the header always matches the signed-in user. | D-28. |
| BR-006 | "Above-threshold guidance" is prepared when the doctor creates an instruction (template, custom text, or both); if there is none, S-028 uses the hospital's default template. | D-24. |
| BR-007 | Only 3 threshold labels: Normal / Above threshold / Not assessed. "Not assessed" only when there is no measured value (Symptom / Chatbot cases). Thresholds come from `spec-ALR.md` BR-004 (configuration table, D-52). | D-15, D-17, D-52. |
| BR-008 | "Send guidance" does not change the case status; only "Close case" moves it to "Resolved". | D-37. |
| BR-009 | For a chatbot case, the clinical web shows the whole conversation of the escalated question (read-only); other conversations of the mother are not shown. | PRD §4 "Seamless Handover"; D-78. |
| BR-010 | **Visibility by role and assignment.** A nurse sees all cases and the quick profile of every mother. A doctor sees the cases and quick profiles of the mothers for whom he is the active responsible doctor (Patient Assignment). A doctor who is on duty also sees those of every mother whose responsible doctor is marked Away, only while that doctor is Away. Exception: a case with no single assigned doctor (BR-011 step 4) is visible to every doctor. | Minimum necessary access to health data; answers §10 Q10 (the nurse sees all cases) and the visibility part of Q16 — D-96 (proposed). *(17/12/2026, D-121 proposed, QA report BUG-29:)* the rule is checked before every action that writes, not only when the case page is opened; the doctor a case is assigned to may always finish it. |
| BR-011 | **Routing of an escalated case.** When the nurse escalates, the system chooses the receiving doctor in this order: (1) the mother's active responsible doctor, if Available; (2) if he is Away, a doctor who is on duty; (3) if his availability cannot be determined, the responsible doctor, and the nurse is warned; (4) if the mother has no active responsible doctor, or he is Away and nobody is on duty, there is no single assignee: the case is visible to every doctor account and the nurse is warned. The case stays with the receiving doctor until it is closed, even if the responsible doctor returns. | The nurse must not have to remember which doctor looks after which mother, and a case must never wait for an absent doctor or fall into a gap. Step 4 is option (d) of §10 Q10, used only as a fail-safe — D-97 (proposed). *(17/12/2026, D-122 proposed, QA report BUG-34:)* (a) a mother with no active responsible doctor goes to the doctor on duty first — step 4 applies only when nobody is on duty; (b) a case whose receiving doctor is later marked Away waits for the doctor on duty too, who is counted on his bell and may act; (c) if no doctor answers within 30 minutes of the escalation (ALR SC-001), the doctor on duty receives it as well. The case keeps its assigned doctor (US-4 scenario 5); only who is told and who may act widens. |
| BR-012 | **Must-escalate cases.** A nurse cannot close a case whose threshold label is "Above threshold", or a chatbot case that the chatbot flagged as danger; she can only escalate it. Every other case that is not yet escalated may be closed by the nurse (BR-001). *D-123 (proposed, QA BUG-33): the must-escalate list also holds a report with a PRD M3 alarm symptom (D-73 and the 7 added by D-123 — WHO PCPNC and CDC Hear Her call them signs for an immediate medical assessment), a "Below threshold" value and a severe-range value (ALR BR-004a). And no case, for either role, is closed before at least one response has been sent to the mother.* | Above-threshold and danger cases need a clinical decision. This changes D-37 for these cases and the wording of MVP v8 §5, so it needs the confirmation of the Client / clinical SME (§10 Q21); where the danger flag is stored: §10 Q24 — D-98 (proposed). |
| BR-013 | **Medicine guidance.** A nurse may only restate what a doctor has already written in the system for this mother (guidance texts, Doctor's instructions, the Visit conclusion). For a question about starting, stopping or changing a medicine, a missed dose, a side effect, or a medicine, vitamin, supplement or herbal product that no doctor prescribed, she does not advise: the system offers a safe template (wording to be reviewed by a doctor) — "Your question has been passed to your doctor. Please do not start, stop or change any medicine, vitamin or herbal product until the doctor replies." — and she escalates. The system cannot detect these questions, so this is a procedure, not a button rule. Guidance templates that mention medicines are created and edited by doctors only; nurses only use them. The medicine template list is empty in the MVP, apart from seed examples labelled "illustrative — not clinically reviewed". | The mothers are pregnant women; the MVP has no prescription data (e-prescribing is Won't) and no clinically approved medicine list — D-99 (proposed), §10 Q15, Q23. |
| BR-014 | **One nurse answers for one case (D-125, proposed — lecturer review 09/12/2026: "one open case for all nurses" leaves nobody responsible).** A nurse takes a case with "Take case" (it replaces "Mark as viewed": taking it records "Viewed"), or by her first action on a free case. From then on only she handles it; the other nurses can open it read-only and it leaves their default list ("My cases and free cases"; "Whole ward" shows it again). Only a nurse **on shift** (`Staff.on_duty`) takes or handles a case; a nurse off shift can only look. *(19/12/2026, D-167, proposed:)* a case is given to one nurse when it is created (BR-023), so "Take case" remains only for a case that nobody holds. The nurse a case is assigned to accepts it with "Acknowledge", which does what "Take case" did and also records when she accepted it. | D-125 (proposed) |
| BR-015 | **Head nurse (D-125, proposed).** A nurse marked `is_head_nurse` sees the whole ward by default, can give an open case to any nurse on shift (herself included) or move it from one nurse to another, and is shown the free cases that waited longer than the response target (30 min, ALR SC-001) so she can assign them. Assigning does not change the status; the assigned nurse accepts with "Take case". *(D-167, proposed:)* each assignment by the head nurse is recorded in CASE_ASSIGNMENT (reason "Head nurse"), and the nurse accepts with "Acknowledge"; once the head nurse holds a case or has assigned it, the case no longer moves by itself (BR-024). *(D-170, proposed:)* she also gives to another doctor an escalated case that a doctor did not answer in time (BR-028, FR-046). | D-125 (proposed); ticket model suggested in the review |
| BR-016 | **Urgent cases are pushed, by level (D-125, proposed).** Every case has one of three levels, shown the same way everywhere: **Urgent** (an alarm symptom, the chatbot's danger flag or a severe-range value — the priority-0 group of D-104/D-122), **High** (above or below threshold), **Routine**. Every clinical-web page shows a banner with the free Urgent and High cases (nurse) or the Urgent cases escalated to him (doctor); the list pages reload every minute. The word "Alert" is not used (ALR BR-010). | D-125 (proposed) |
| BR-017 | **Time limits by level come from RESPONSE_RULE (D-130, proposed).** For each level the configuration table holds `take_within_min` (a free case must be taken by then), `act_within_min` (a taken case must get guidance, an escalation or closing by then; an assigned case must be taken by then), `doctor_after_min` (Urgent only: when the doctor on duty may take over, BR-020) and `interrupts` (BR-021). Like thresholds, the limits are never written in the code; every row is Pending SME (§10 Q29). Team draft: Urgent 5 / 10 / 15 min, High 15 / 30 min, Routine 30 / 120 min; ALR SC-001 (first response within 30 min) is unchanged. *(D-167, proposed:)* for a case assigned by the system the two limits mean: `take_within_min` — from the assignment to the acknowledgement, else the case moves to a backup; `act_within_min` — from the creation of the case to the acknowledgement, else it moves to the head nurse (BR-024). A case acknowledged but given no guidance, escalation or closing within `act_within_min` is still shown to the head nurse as "no action in time". Until v1.13.0 this rule gave `act_within_min` to an assigned case not yet taken while the code used `take_within_min`; v1.13.0 settles it as written here. *(D-169, proposed:)* team draft now Urgent 5 / 15 (doctor 15), High 10 / 30, Routine 10 / 30; `act_within_min` counts until the case is **handled** — guidance sent, escalated or closed — and "Acknowledge" alone does not stop it; RESPONSE_RULE also holds `load_weight` (BR-026). | D-130 (proposed); timed escalation of Vocera and TigerConnect (`docs/build/cli-workflow-benchmark.md`) |
| BR-018 | **Someone answers for every open case, at every moment (D-131, proposed).** The nurse who holds it while she is on shift; when it is free, the head nurse on shift; when no head nurse is on shift, the doctor on duty. The case page and the list name that person. *(D-167, proposed:)* with BR-023 a case is free only while no nurse is present, so the head nurse and the doctor on duty answer for a case mainly at night and after step (b) of BR-024. | D-131 (proposed); lecturer review 09/12/2026 ("whose responsibility in the end?") |
| BR-019 | **Shifts and handing back (D-131, proposed).** A nurse is on shift when one of her STAFF_SHIFT rows covers the current weekday and time. The nurse who holds a case may hand it back; when her shift ends, her open cases count as free (they keep her name as the last holder) and go back to the banner. Doctors keep STAFF.`on_duty` (D-97). *(D-167, proposed:)* handing a case back assigns it at once to another nurse present by BR-023 (reason "Handed back"), and at the end of a shift her open cases are assigned to the nurses present (BR-025) instead of becoming free. | D-131 (proposed); role-based routing at shift change (TigerConnect) |
| BR-020 | **The doctor on duty takes over an urgent case nobody took (D-131, proposed).** A free Urgent case that waited past `doctor_after_min`, or any free Urgent case while no nurse is on shift, appears in the banner of the doctor on duty, who may take it over: it becomes "Escalated to doctor", assigned to him, with the skipped "Viewed" step recorded under his name (D-43). Nothing changes by itself: a person always acts. *(D-167, proposed:)* "free" now reads "not acknowledged": the doctor on duty may take over an Urgent case whose current assignment is not acknowledged `doctor_after_min` after the case was created, a case of any level that reached step (b) of BR-024 while no head nurse is present, and any Urgent case while no nurse is present. Such a case shows in his banner and his Notifications list. *(D-169, proposed:)* an Urgent case given to a doctor (BR-023 "Doctor on duty", BR-024 doctor steps) is taken over by that doctor, or by any available doctor once it reached "All doctors"; taking it over is how he accepts it. | D-131 (proposed); BR-011 order kept for nurse escalations |
| BR-021 | **Only the levels marked `interrupts` interrupt (D-130, proposed).** To interrupt is to call for attention while the staff member is doing something else — today a count in the page title and a short sound; High and Routine cases wait in the banner and the list. Team draft: only Urgent interrupts, to limit alarm fatigue. | D-130 (proposed); AAMI on alarm fatigue |
| BR-022 | **A mother's cases prefer her nurse (D-132, proposed).** When a mother already has an open case held by a nurse on shift, the case page names that nurse as "her nurse" and the assign form marks her first; nobody is forced. *(D-167, proposed:)* continuity is now the first rule of BR-023, not only a hint; the assign form still lists her nurse first. | D-132 (proposed); primary-nurse routing; to check in the interviews (§10 Q31) |
| BR-023 | **A new case is given to one nurse at once (D-167, proposed).** When a case is created (`spec-ALR.md` FR-021), the system assigns it to one nurse who is present (BR-025), in this order: (1) the nurse who already holds an open case of the same mother; (2) the nurse with the fewest open cases — on a tie, the nurse who most recently held a case of this mother, then by name. The head nurse is chosen only when she is the only nurse present. A nurse at her `max_open_cases` is skipped unless every nurse present is at it (BR-026). When no nurse is present the case has no holder: any nurse on shift may take it, and the system assigns it as soon as a nurse is present. The other nurses see the case read-only (BR-014). Every assignment is a CASE_ASSIGNMENT row. *(D-169, proposed:)* (1) with no nurse present, a case that is **not Urgent** goes, by the same order, to a nurse on the roster — on shift, not started, not Away or ended, not past `checkin_grace_min` — who gets it as soon as her first request starts her shift; (2) an **Urgent** case with no nurse present is given to the doctor on duty (reason "Doctor on duty"; no doctor on duty: "All doctors"); a nurse present before a doctor took it over gets it (reason "New case"); (3) "least loaded" is the lowest load in points (BR-026). | Lecturer review 09/12/2026 ("nobody gives work to a whole group"); replaces "the first nurse who takes it" of D-125 and makes D-132's hint the first rule; working assumption G3 (§10 Q31) |
| BR-024 | **A case moves by itself when nobody acknowledges it (D-167, proposed).** The nurse a case is assigned to acknowledges it ("Acknowledge", which records "Viewed" when the case was not viewed) or acts on it (guidance, escalation, closing). While the current assignment is not acknowledged: (a) `take_within_min` after the assignment, the case moves once to a backup — another nurse present who is not the head nurse, chosen as in BR-023; (b) `act_within_min` after the case was created, it moves to the head nurse present, or, when no head nurse is present, the doctor on duty answers for it and may take it over (BR-020). Moves (a) and (b) stop once the head nurse holds the case or has assigned it (BR-015): from then on she decides, with the banner of FR-032. The limits come from RESPONSE_RULE only (BR-017). A due move is worked out and written when a page reads the case; no background job runs. *(D-169, proposed — amends (a), (b) and the head nurse's part:)* (a) stays once per case, `take_within_min` after the current assignment; with no other nurse present the doctor on duty is the backup. (b) `act_within_min` after the case was created, unless it was **handled** (guidance sent, escalated or closed) — acknowledged or not. The case held by the head nurse after (b) must be given on (BR-015) or handled within `take_within_min`, else the system reassigns it. A nurse given the case by the head nurse, by the system ("Reassigned"), at a shift end or after an absence has `take_within_min` to acknowledge and `act_within_min` to handle it from that moment, else it goes back to the head nurse present. With no head nurse present, (b) and these moves reassign a case that is not Urgent to the nurse present with the lowest load other than the head nurse and the previous holder (reason "Reassigned"; nobody: the doctor on duty), and give an Urgent case to the doctor on duty. Doctor steps of an Urgent case: not taken over within `take_within_min`, or passed on (FR-045) → the mother's responsible doctor when available ("Responsible doctor"), else every doctor ("All doctors"). Step 3 (a call outside the system) is open (§10 Q39). | D-131's "Nothing moves by itself" left a late case waiting until someone noticed it; timed escalation of Vocera and TigerConnect (`docs/build/cli-workflow-benchmark.md`); working assumptions G1, G2 (§10 Q29, Q30) |
| BR-025 | **Start shift, present, Away and End shift (D-167; amended by D-168, proposed).** A nurse is present when she is on shift (BR-019), has started her shift, has not marked herself Away and has not ended her shift. *(D-168:)* she starts her shift with "Start shift" once her shift has begun; it holds until the end of her time on shift (a day shift followed at once by a night shift of hers is one time on shift). Until she starts it she is treated as off shift for every action: she can open cases but cannot take, acknowledge or act on them (BR-014), the head nurse cannot assign her a case (BR-015), she gets no new case and is not a backup (BR-023, BR-024 (a)), and she cannot mark herself Away or end her shift. "Away" (back with "I'm back") keeps her cases and their limits but gives her no new case. "End shift" ends her presence, and her start of shift, until her next shift; it is refused while she holds an open case without a handover note (current status, what was done, what is next). Her open cases are then assigned to the nurses present by BR-023 (reason "Shift end"), with her note. When her shift ends without "End shift", her open cases are assigned the same way when a page next reads them, without a note, and the case history says so. *Until v1.14.0 this rule said: "There is no 'Start shift': being on the roster is being present" (D-167); D-168 replaces that sentence.* *(D-169, proposed — replaces D-168's click:)* the start of shift is recorded at her first clinical-web request or action of her time on shift; an action she takes before is not refused, it starts her shift. "End shift" sends her cases to a nurse present, else to a nurse on the roster of the next shift (with her note); it is refused while no other nurse is present or on the roster and none is on shift when her time on shift ends. | Handover at shift change (TigerConnect role-based routing); working assumption G6 (§10 Q34). D-167 left out "Start shift" because the hosted demo starts from fresh data at every deploy and BR-024 (a) covers a missing nurse; D-168 (Hải Anh's question, 20/12/2026) adds it because a nurse on the roster who did not come was still given new cases, each one waiting `take_within_min` before it moved. The demo keeps working with seed start-of-shift rows and the button (D-168) |
| BR-026 | **A cap of open cases per nurse (D-167, proposed).** STAFF.`max_open_cases` (nurses only; team draft 8) caps BR-023. When every nurse present is at her cap, the case still goes to the least loaded one, and it is shown as "over the cap" in the banner of the head nurse present, otherwise of the doctor on duty. *(D-169, proposed — replaces the count:)* the load of a nurse is the sum of `load_weight` (RESPONSE_RULE; team draft Urgent 3, High 2, Routine 1) of her open cases, against STAFF.`max_load` (team draft 16 points, replaces `max_open_cases`); a nurse at or above it is skipped, "over the cap" means above it. | Working assumption G4 (§10 Q32) |
| BR-027 | **A nurse who has not started her shift is absent after a grace (D-168, proposed).** A nurse on shift who has not started her shift `checkin_grace_min` minutes after the start of her time on shift (STAFF_SHIFT; team draft 15 min, Pending SME — §10 Q36) is absent: each open case she holds is assigned to a nurse present by BR-023 (reason "Absent"), or has no holder when nobody is present (BR-018). The move is worked out and written once, when a page reads the case; no background job runs (as BR-024). While she is absent, the head nurse present sees in her banner and on the roster page that this nurse has not started her shift and how late she is. When she starts her shift late she is present from then on; the cases that moved stay where they are. The grace is configuration, never a number in the code. *(D-169, proposed:)* team draft grace 10 min; a nurse who starts late is present at once, the cases that moved stay where they are, and the roster page shows how late she started. | The head nurse learns at once who did not come (Hải Anh's question, 20/12/2026), and a case still held by that nurse — for example one from her previous shift that no page has read since (BR-025) — does not wait for her; an acknowledged case is never moved by BR-024 |
| BR-028 | **A case a doctor holds and does not answer in time goes to the head nurse (D-170, proposed).** An escalated case that the doctor holding it (`assigned_doctor_id`) has not **handled** — a response to the mother sent by a doctor, or closing it; taking it over alone does not count — `act_within_min` of its level (RESPONSE_RULE; team draft Urgent 15 min, High and Routine 30 min) after it reached him (the escalation, his take-over, or the latest move to a doctor) goes to the head nurse present (CASE_ASSIGNMENT reason "Doctor overdue"). The doctor keeps it until she gives it on; his answer in the meantime still counts. She gives it on (FR-046) to: (1) the doctor on duty; (2) when the doctor on duty is the doctor who let it run late or is not Available, the **backup doctor on duty** (STAFF.`backup_on_duty`, Available); (3) else the mother's responsible doctor when Available and not that doctor; (4) else every doctor (no single assignee, as BR-011 step 4). When she has not given it on within `take_within_min` of the "Doctor overdue" row, or no head nurse is present, the system gives it on the same way. The doctor it goes to has `act_within_min` from that moment; the same steps apply again. Limits from RESPONSE_RULE only (BR-017); moves worked out when a page reads the case (as BR-024). Reminders every `take_within_min` are not built yet (part B); how the backup doctor is set on the roster is open (§10 Q40). | Team review of the doctor screens, 21/12/2026 ("the doctor flow is missing this part"); answers of Trung, 21/12/2026 |
| BR-029 | **Reminders come from RESPONSE_RULE (D-171, proposed).** A case is reminded to the staff member who holds it — the nurse it is assigned to once she acknowledged it, while it is Not viewed or Viewed and she has not handled it (a response to the mother) since the start of its limit (BR-024: its creation, or the latest restart); the doctor who holds an escalated case while no doctor has answered since the escalation or the latest move to him (BR-028) — at start + k × `take_within_min` (k = 1, 2, …) while that is before start + `act_within_min`, when the case moves on by BR-024 (b) or BR-028. Team draft: Urgent every 5 min and handed on at 15; High and Routine every 10 min and handed on at 30. The reminder is shown on the page she has open (no push, no stored row): a pop-up for a level with `interrupts` = 1 (BR-021), a small box for the others. It is not a new limit: the moves stay those of BR-024 and BR-028. The case list shows, for each open case, the time left before its current limit and how many reminders were shown. | D-171 (proposed); team design canvas "Nhắc 5 / 10 / 15 phút", "Nhắc ca thường (30)". |

**Permission table (D-29, D-37, D-43, D-44, D-96 – D-99)**

| Action | Nurse | Doctor | Notes |
|---|---|---|---|
| View the queue and the quick profile | Yes — all mothers | Yes — his own mothers; an on-duty doctor also the mothers of an Away responsible doctor (BR-010) | D-96 |
| Mark as viewed | Yes | No (button not shown) — an escalated case already has its "Viewed" step recorded | D-43 as revised; status never moves backwards |
| Escalate to doctor | Yes | No (button not shown) | Wireframe S-064 |
| Send guidance to the mother | Yes | Yes — cases "Escalated to doctor" only | No status change (D-37); CLI-02 |
| Close case (→ Resolved) | Yes — only cases **not** escalated to a doctor and not a must-escalate case (BR-012); button hidden / disabled otherwise | Yes — cases "Escalated to doctor" only | D-37, D-98; CLI-02 |
| Clear red flag | No | Yes — by using "Close case" on an "Escalated to doctor" case | D-44 |
| Add / edit Doctor's instructions | No (view only) | Yes | Form labelled "Doctor only" |
| Create / edit guidance templates (including any about medicines) | No (use only) | Yes | BR-013, D-99 (proposed) |
| Receive an escalated case | — | Yes — the responsible doctor; the on-duty doctor when he is Away; every doctor in the fail-safe case | BR-011, D-97 (proposed) |
| Take a case / handle it (BR-014) | Yes — on shift and started (D-168), a case that nobody holds or one assigned to her | — | D-125, D-167, D-168 (proposed) |
| Acknowledge a case assigned to her (BR-024) | The nurse it is assigned to | — | D-167 (proposed) |
| Away / I'm back / End shift with a handover note (BR-025) | Yes — for herself, after she has started her shift (D-168) | — | D-167, D-168 (proposed) |
| Start shift (FR-044, BR-025) | Yes — for herself, once her shift has begun, once per time on shift | No | D-168; recorded automatically at her first request since D-169 (proposed) |
| Pass an Urgent case given to him to another doctor (FR-045) | No | Yes — the doctor it is given to, before he takes it over | D-169 (proposed) |
| Give to another doctor a case a doctor did not answer in time (FR-046, BR-028) | Head nurse only | No | D-170 (proposed) |
| View the roster page (FR-043) | Yes | Yes | D-168 (proposed) |
| Act on a case another nurse holds | No — view only | — | D-125 (proposed) |
| Assign / move a case to a nurse (BR-015) | Head nurse only | No | D-125 (proposed) |
| Hand back a case (BR-019) | The nurse who holds it | — | D-131 (proposed) |
| Take over a case nobody acknowledged (BR-020) | — | The doctor on duty: an Urgent case past `doctor_after_min`, a case at step (b) of BR-024 with no head nurse present, or an Urgent case while no nurse is present | D-131, D-167 (proposed) |

### 5.3 Behaviour on the internet (EARS, Session 11)

| ID | Requirement | Kind |
|---|---|---|
| E-1 | IF a visitor without the team password opens a clinical-web page (`/staff…`), the reset of the sample data or the account test tool, THEN THE SYSTEM SHALL answer HTTP 401 and show no case data. | permission (D-82) |
| E-2 | IF the hosting platform has no staff password configured, THEN THE SYSTEM SHALL refuse every clinical-web page instead of opening it. | permission (D-82) |
| E-3 | WHILE two staff members act at the same time, THE SYSTEM SHALL apply their actions one after the other, so no action is lost or mixed. | failure (found before deploying: one database connection) |
| E-4 | IF a signed-in staff member opens `/staff/{id}/…` with an `{id}` that is not his own `staff_id`, THEN THE SYSTEM SHALL refuse the request (HTTP 403) and show no case data. | permission (D-107, proposed) |
| E-5 | IF a staff member whose `staff_role` is Nurse sends a Doctor-only action (closing a case "Escalated to doctor", adding or editing Doctor's instructions), THEN THE SYSTEM SHALL refuse it whatever the buttons on the screen show. | permission (D-107, BR-004, proposed) |
| E-6 | IF a nurse who is not on shift, or who does not hold the case, sends an action on it, THEN THE SYSTEM SHALL refuse it (HTTP 403 off shift, 409 held by another nurse) and change nothing. | permission (D-125, proposed) |
| E-7 | WHERE the app runs inside the hospital, THE SYSTEM SHALL accept clinical-web sign-in only from the hospital network or its VPN and from registered devices, and SHALL record each sign-in and each case action with the staff member and the time. **Not built:** the hosted demo has one team password (D-82); this is a requirement on the hospital deployment, to be agreed with Thu Cuc IT (§10 Q28). | permission (D-125, proposed) |
| E-8 | WHEN a staff member opens a clinical-web page that shows mothers' names, opens a case, or carries out an action on a case, THE SYSTEM SHALL record the time, the staff member, the action and the ids of the case and the mother — no name, value or text — in a log whose rows cannot be changed or deleted; the same view again within 10 minutes is not repeated. The staff member is the one picked at sign-in until §10 Q11 is answered. | permission (D-174, proposed; the case-action half of E-7) |

## 6. Key entities

This module does **not** redefine Case: a case in the queue is the **Case** entity of `spec-ALR.md` §6 (D-41). Entities specific to `CLI`:

| Entity | Attributes | Relationships |
|---|---|---|
| Staff (clinical staff) | staff_id (UUID; Required), full_name (VARCHAR(100); Required), `role` (ENUM: Nurse / Doctor — D-49; Required), login_account — web sign-in account (VARCHAR(100); Required) `[NEEDS CLARIFICATION: provisional type — §10 Q11]`, availability (ENUM: Available / Away; Required; Doctors only; default Available), on_duty (BOOLEAN; Required; default false — doctor: the doctor on duty (D-97); nurse: not used since D-131, see Staff Shift), is_head_nurse (BOOLEAN; Required; default false; nurses only — BR-015, D-125 proposed) — MVP: seed data, no screen; later read from the hospital roster (D-97, §10 Q22). *(D-131, proposed:)* for a nurse, being on shift comes from Staff Shift; her `on_duty` stays false. max_open_cases (INT; Required for a Nurse, empty for a Doctor; team draft 8 — BR-026, D-167 proposed) *(D-169, proposed:)* `max_load` (INT; Optional — nurses only; the most points of open cases she is given by BR-023, team draft 16) replaces `max_open_cases`. | handles many Cases; has many Case Assignments and Staff Presence rows; has many Staff Shifts; a doctor creates many Watch-Flags; writes many Staff Responses *(D-170, proposed:)* backup_on_duty (BOOLEAN; Required; default false; doctors only, never with on_duty — the backup doctor on duty of BR-028). |
| Staff Shift *(D-131, proposed)* | shift_id (UUID; Required), staff_id — a Staff with role Nurse (UUID; Required), weekdays — ISO weekday digits, e.g. "1234567" (VARCHAR(7); Required), start_time (TIME `HH:MM`; Required), end_time (TIME `HH:MM`; Required — before start_time = the shift runs past midnight), checkin_grace_min — minutes after the start of the shift before a nurse who has not started it is absent (INT; Required; team draft 15, Pending SME — BR-027, §10 Q36, D-168 proposed) *(D-169, proposed:)* `checkin_grace_min` team draft 10. | belongs to 1 Staff; seed data standing in for the hospital roster (§10 Q22, Q30); no screen to edit it — shown read-only on the roster page (FR-043, D-168 proposed) |
| Response Rule *(D-130, proposed)* | level (ENUM: Urgent / High / Routine; Required; key), take_within_min (INT; Required), act_within_min (INT; Required), doctor_after_min (INT; Optional — Urgent only), interrupts (BOOLEAN; Required), source (VARCHAR(100); Required), confirmation_status (ENUM: Confirmed / Pending SME; Required), effective_from (DATE; Required) *(D-169, proposed:)* `load_weight` (INT; Required — points one open case of this level adds to a nurse's load, BR-026; team draft Urgent 3, High 2, Routine 1). | configuration read by BR-017, BR-020, BR-021; no relationship |
| Case Assignment *(D-167, proposed)* | assignment_id (UUID; Required), case_id (UUID; Required), staff_id — the nurse who holds the case from then on (UUID; Optional — empty: no nurse was present), assigned_at (DATETIME; Required), reason (ENUM: New case / Late / Handed back / Shift end / Head nurse / Taken / Absent — D-168 proposed, BR-027; Required), assigned_by — the head nurse, for reason "Head nurse" (UUID; Optional), acknowledged_at (DATETIME; Optional), handover_status, handover_done, handover_next — the note of the nurse who ended her shift (VARCHAR(500) each; Optional — the three together) *(D-169, proposed:)* reason also "Reassigned" (the system, BR-024, staff = a nurse), "Doctor on duty" and "Responsible doctor" (an Urgent case given to a doctor, staff = that doctor), "All doctors" (no staff: every doctor available may take it over); `assigned_by` also records the doctor who passed it on (FR-045). | belongs to 1 Case (`spec-ALR.md` §6) and 0..1 Staff; the latest row of an open case names the same nurse as CARE_CASE.`claimed_by` (BR-023 – BR-025) *(D-170, proposed:)* reason adds "Doctor overdue" (staff = the head nurse, BR-028) and "Backup doctor" (staff = the backup doctor on duty); for an escalated case the doctor rows also set CARE_CASE.`assigned_doctor_id`, and `assigned_by` names the head nurse who gave it on (FR-046). |
| Staff Presence *(D-167, proposed; status On: D-168, proposed)* | presence_id (UUID; Required), staff_id — a Staff with role Nurse (UUID; Required), status (ENUM: Away / Off / On; Required — On: she started her shift, FR-044), since (DATETIME; Required — On: when she clicked "Start shift"), until (DATETIME; Optional — Away: empty until she is back; Off: the end of her time on shift; On: the end of her time on shift, set to the time of "End shift" when she ends it, empty only when her shifts do not end within a week — the demo nurse, D-131) *(D-169, proposed:)* On is written by the system at her first request or action (FR-044). | belongs to 1 Staff; *(D-168:)* present while on shift = a current On row and no current Away or Off row (BR-025); until v1.14.0, no current row = present |
| Patient Assignment (responsible doctor) | patient_id (UUID; Required), doctor_id — Staff with role Doctor (UUID; Required), valid_from (DATE; Required), valid_to (DATE; Optional — empty = still active) | 1 mother has at most 1 active responsible doctor, assigned by the hospital (D-68, §10 Q10 option (b)); seed data in the MVP — no assignment screen or FR (DM-10); used by ALR FR-009 |
| Case Status History | case_id (UUID; Required), status (ENUM: Not viewed / Viewed / Escalated to doctor / Resolved; Required), changed_at (DATETIME; Required), changed_by — staff_id (UUID; Optional — empty when role = System), role (ENUM: System / Nurse / Doctor; Required — "System" writes the first "Not viewed" row, `spec-ALR.md` FR-021) | belongs to 1 Case (`spec-ALR.md` §6) — D-43 |
| *(reference)* Staff Response | see `spec-ALR.md` §6 | created by FR-024 |
| *(reference)* Watch-Flag | see `spec-HLT.md` §6 | created / edited by FR-025 |
| *(reference)* Visit, Patient Clinical Profile | see `spec-HLT.md` §6 (D-42) | read by FR-007, FR-010 |

*Quick Note is removed with FR-011 (CLI-03). Types (X-07 / DM-25): every attribute is written `name (TYPE; Required/Optional)`; types marked "provisional" depend on the open question named next to them.*

## 7. Screens involved

### 7.1 Screens with a mockup and a Screen Spec file

| Screen ID | Screen name | Priority | Screen Spec file |
|---|---|---|---|
| S-061 | Cases to handle — Nurse (web) | Should | `screens/screen-spec-S-061.md` (mockup for the Nurse role) |
| S-061D | Cases to handle — Doctor (web) | Should | `screens/screen-spec-S-061D.md` (D-103, proposed) |
| S-064 | Mother quick profile + case handling — Nurse (web) | Should | `screens/screen-spec-S-064.md` (mockup for the Nurse role) |
| S-064D | Mother quick profile + case handling — Doctor (web) | Should | `screens/screen-spec-S-064D.md` (D-103, proposed) |

`S-061D` and `S-064D` are role views of the same pages as `S-061` and `S-064` (precedent: `S-025A`): the app has one page for each screen and shows the Nurse or the Doctor content by the `staff_role` kept in the session (D-107, proposed).

### 7.2 Screens without a mockup

S-061 and S-064 cover the work of "Nurse Alert review" (S-056 – S-058): the nurse views the queue on S-061 and handles a case on S-064. The IDs below are kept for traceability.

| Screen ID | Screen name | Priority | Note |
|---|---|---|---|
| S-054 | Nurse Login | Should | no mockup; web sign-in `[NEEDS CLARIFICATION: §10 Q11]` |
| S-055 | Nurse Home Screen | Should | content is in S-061 |
| S-056 | Alert Management Screen | Should | content is in S-061 |
| S-057 | Alert List Screen | Should | = "Cases to handle" table on S-061 |
| S-058 | Alert Detail Screen | Should | = Report block on S-064 |
| S-059 | Doctor Notification Screen | Should | no mockup; **built in the v1.0.0 app** as `/staff/{id}/notifications`, reached from the "Notifications" bell (no push / SMS — ALR-03). **Doctor** (S-061D): the cases "Escalated to doctor" assigned to him (ALR FR-009, D-68, BR-011), each line naming the nurse who escalated it and when (Case Status History), the ones he has not answered yet first. **Nurse** (S-061): the cases "Not viewed", above threshold (Threshold Rule) or with an alarm symptom (D-73) first, then the longest wait — D-109 proposed, one more way into the same queue that D-104 signals inside the list; **D-105 (proposed) would hide the bell for the Nurse — Ánh and Chi to settle** (§10 Q5). Derived from the cases, not stored, no read / unread state (DM-32); content answered in §10 Q20 |
| S-060 | Doctor Login Screen | Should | no mockup; as S-054 |
| S-062 | Patient List Screen | Should | "Patients" item in the S-061 / S-064 sidebar; not drawn |
| S-063 | Patient Selection Screen | Should | not drawn |
| S-065 | Risk Alert Review Screen | Should | no "Review" button; "View report ›" opens S-064 `[NEEDS CLARIFICATION: is S-065 still needed — §10 Q9]` |
| S-066 | Smart Messaging Screen | Should | no entry point from S-061 / S-064 → not in the MVP |
| S-067 | Clinical Decision Screen | Should | the handling decision is in the Report block on S-064 |
| S-068 | Patient Status Update Screen | Should | the status change is in the Report block on S-064 |
| S-069 | Care Note Screen | Should | content for the mother: "Send guidance" on S-064 (Quick notes are Won't — CLI-03) |

### 7.3 Differences in the v1.0.0 app (D-79 – D-85)

| Item | v1.0.0 app | Source |
|---|---|---|
| Overview (new, no Screen ID yet) | `/staff/{id}/dashboard`: open, not viewed (longest wait), above threshold, escalated (and "assigned to me" for a doctor); bars by status; "Needs attention" groups — above threshold not viewed, PRD M3 alarm symptoms (D-73), no response yet, escalated without a doctor answer, from the chatbot; every number opens the cases behind it; filters by source and received date. Read-only; no time limit or new threshold | D-85 |
| Case board (new, no Screen ID yet) | `/staff/{id}/board`: one column per status, open cases oldest first, a card opens S-064. The Nurse sees the four statuses; the Doctor sees only "Escalated to doctor" and "Resolved" (D-114, proposed) | D-85, D-114 |
| S-061 | Unchanged; also filtered from the Overview (`?flag=`) | D-85 |
| S-059 (new build) | `/staff/{id}/notifications`, opened from the bell by a nurse as well as a doctor; derived from the cases, nothing stored (DM-32) | D-109 |
| Sign-in (Q11) | The staff member enters a username (STAFF.`login_account`, §6) and the one shared team password; the app looks the username up in STAFF (column `role`: Nurse / Doctor); after a successful sign-in the session keeps `staff_id` and `staff_role`. Real authentication stays outside the MVP until staff accounts are decided | D-82, D-107 |
| Routes and roles | `/staff/{id}/…` stays as it is; no duplicated routes for the Doctor. The server takes the role from the session, never from `{id}`, refuses an `{id}` that is not the session's `staff_id`, and checks the permission of every action (BR-004, BR-012), not only the buttons shown | D-107 (proposed) |
| Staff answer | A hint under the guidance field: "- " lines become the mother's to-dos, a "Hẹn khám:" line the follow-up visit (S-009 detail) | D-81, review (Tâm) |
| S-061 priority *(D-122, proposed)* | "Priority" order: (1) PRD M3 alarm symptoms (D-73) and the chatbot's danger flag (D-101) on a case not yet resolved; (2) "Above threshold" and "Not viewed"; (3) the rest — each group by longest wait (QA report BUG-30; extends D-104 / SR-006) | D-122 |
| S-061 waiting time *(D-122, proposed)* | A case still without any staff response 30 minutes after it was opened (ALR SC-001) shows "No response after 30 min" under its waiting time. Changes D-85 ("no limit, no colour") (QA report BUG-34) | D-122 |
| S-061 / S-064 severe range *(D-123, proposed)* | A value in the severe range of ALR BR-004a counts as an alarm: first in "Priority", tag "Severe range" in the list and on the case; a "Below threshold" value is ordered with "Above threshold" (Priority group 2) | D-123 |
| S-064 close *(D-123, proposed)* | "Close case" appears only once a response has been sent; until then the page says "Send guidance to the mother before closing the case."; the reason line names an alarm symptom or a low value as well (BR-012) | D-123 |

### 7.4 Screen changes needed by v1.9.0-draft (proposed)

| Screen | Change | Source |
|---|---|---|
| S-064 | Next to "Escalate to doctor": "Will be sent to: Dr. …" and the fail-safe warnings. Show the mother's responsible doctor and his availability (Available / Away). Hide / disable "Close case" for a must-escalate case. Hint under the nurse's guidance field: no advice on medicines that no doctor prescribed (safe template). | FR-026, FR-027, BR-012, BR-013 |
| S-061 | Nurse: all cases. Doctor: only the cases allowed by BR-010. The "Notifications" list shows the cases assigned to the signed-in doctor, plus fail-safe cases. | BR-010, BR-011 |
| S-061 (Nurse) | Default filter "Not viewed"; default sort "Priority"; a "Waiting" column; "Home (n)" shows the number of "Not viewed" cases; no "Notifications" button. | D-102, D-104, D-105 |
| S-061D, S-064D (Doctor, new) | Doctor versions of the two screens: "Notifications (n)", default filter "Escalated to doctor", the responsible doctor and his availability, the on-duty banner, Doctor's instructions, Send guidance, Close case. | D-103, D-105, D-106 |
| Screen Spec files | `screens/screen-spec-S-061.md` and `S-064.md` describe the Nurse; `S-061D.md` and `S-064D.md` describe the Doctor — updated together with this spec (17/11/2026). | D-103 |

### 7.5 Screen changes needed by v1.14.0 (D-168, proposed)

| Screen | Change | Source |
|---|---|---|
| Roster (new, `[NEEDS CLARIFICATION: Screen ID — §10 Q37]`) | `/staff/{id}/roster`, a "Roster" item in the clinical-web navigation for every staff member: the week grid of the nurses' shifts and the "Working now" panel; read-only, no mother's data. No mockup. | FR-043, US-6 |
| Shared clinical header | For a nurse whose shift has begun and who has not started it: "Start shift" and a one-line notice; Away and End shift are shown only once she has started her shift. | FR-044, BR-025 |
| Banner (head nurse) | A line for each nurse who has not started her shift past the grace, with how late she is. | BR-027 |
| S-064 Assignment history | Reason "Absent". | BR-027, FR-042 |

### 7.6 Screen changes by v1.17.0 (D-171, proposed)

The team's design canvas "Ref UI màn Y tá v8 / BS v1 / ĐDT v2" (29 frames), for what D-159 left out, and the screens of BR-028. No mockup file in `screens/` yet (Chi).

| Screen | Change | Source |
|---|---|---|
| Clinical-web menu | By role. Nurse — Work: Overview, Case list; System: Notifications. Head nurse — Coordinate: Assign cases, Overview, Roster; My cases: Case list; Follow-up: Measures; System: Notifications. Doctor — Work: Overview, Case list; System: Notifications. The Case board, the Roster and Measures leave the other menus; their addresses still open them (FR-043: the Roster is linked from the Overview). | D-171 (1) |
| S-061 Case list (nurse) | A nurse who is not the head nurse sees only the cases assigned to her: no "Mine and free", "Nobody has taken" or "Whole ward" tabs; default filter "To handle" (Not viewed and Viewed). The head nurse keeps the tabs. | BR-023, D-171 (2) |
| S-061 / S-061D | Order "Due soonest" (default for both roles): the time left before the case's current limit, late first, cases with no limit last; "Priority" and "Newest" remain. Each open row: time left as words and a bar (green; amber once no more than `take_within_min` is left; red once late) and how many reminders were shown. One line above the list states the act limits of RESPONSE_RULE. | BR-017, BR-024, BR-028, BR-029 |
| Every clinical-web page | In-page reminders (pop-up for Urgent, small box for the others) with "Open case now" and "Seen". The sound switch: off is a red button "Sound for urgent cases is off · Turn on"; on the first page of a shift with the sound off, a box asks to turn it on. | FR-047, BR-021, BR-029 |
| Assign cases (head nurse) | "{n} cases need you to assign them", urgent first; on each case why it is here, one button "Assign to {name}" (FR-036 suggestion) with her open cases, "Someone else", "Handle it myself"; a 5-second "Undo" before it is sent. Right column "Who is free": nurses present by load, then "Cannot be given now" (Away, not started), then the doctor on duty and the backup doctor on duty. | FR-030, FR-036, D-171 (6) |
| Overview (head nurse) | A line "{n} cases need you to assign them" with a link to Assign cases. | FR-030 |
| Roster | One card per day; the head nurse's name with a yellow border; on today's card an orange dot (Away) or a red dot (not started). | FR-043, BR-025, BR-027 |
| S-061 / S-064 (escalated case) | "Doctor: {name}" — the doctor who has it now — or "Waiting for the head nurse" in place of the nurse. A doctor who opens a case given to another doctor sees "This case is now with another doctor" (who, since when) and a link to his list, still refused (403). | BR-028, FR-046 |
| S-059 Notifications (nurse) | Back for nurses (changes D-105): the cases given to her, newest first, by whom, why, when, "New" until acknowledged; the menu counts the new ones. | FR-047 |
| S-064 Actions | No "Hand back" button. | FR-033 (amended) |

## 8. Success criteria (mandatory)

| SC ID | Criterion | How it is measured |
|---|---|---|
| SC-001 | From one screen, a nurse can tell which case to handle first and where it came from. | Walkthrough with a nurse scenario: find the first case to handle without help. |
| SC-002 | A doctor opening an escalated case sees enough context (metric history, visits, symptoms, mother's note) to decide without asking the nurse again. | Walkthrough: count the questions the doctor has to ask that a field on the screen should have answered. |
| SC-003 | The mother sees the response and the new status right after clinical staff act. | End-to-end test: act on S-064, check S-026 / S-009 on the mother's side. |

## 9. Assumptions

- A case in the queue is the Case entity of `spec-ALR.md` (D-41); this module stores no copy.
- `F-066` (Actor Admin) is a DBIZ2 labelling error (D-49) and is not built as an Admin feature.
- For the demo, the availability and on-duty status of each Doctor are seed data. The demo shows two situations by loading two seed variants: the responsible doctor Available, and the responsible doctor Away with another doctor on duty (D-97).
- The hospital's own duty roster, if it exists, becomes the read-only source later (§10 Q22); until then the nurses' shifts are seed data in Staff Shift (D-131, proposed) and the doctors' status stays in Staff.
- *(Superseded by D-125, proposed:)* the head nurse is a nurse with `is_head_nurse`; there is one, on the day shift, in the seed.
- *(D-168, proposed:)* the demo at the seed NOW (27/09/2026 10:00) starts with the day-shift nurses already started at 07:00 (seed rows); on the live demo, which uses the real time, the demo nurse clicks "Start shift", and until then new cases have no holder (BR-018).

## 10. Open questions

| # | Question | Blocking? | Owner | Status |
|---|---|---|---|---|
| 4 | S-054 / S-060 (sign-in), S-059, S-062, S-063, S-065 have no mockup. | No | UX/UI | Open |
| 5 | Default filter of S-061 (the wireframe highlights "Not viewed (2)"); **and what the "Notifications" bell shows for a nurse** (S-061 #4). | No | UX/UI | *Filter:* decided 17/11/2026 by Sang, D-102 proposed, **CLI owner (Trung) and S-061 owners (Ánh, Chi) to review**: the nurse's list opens on "Not viewed"; the doctor's stays "Escalated to doctor" (CLI-02); opened from the Overview's "Needs attention" it stays "All" for that group. Nurse sort "Priority", the "Waiting" column and the count on "Home (n)": D-104 (proposed, 17/11/2026). *Bell:* **two proposals, to settle (Ánh / Chi)** — D-105 hides it for the Nurse, D-109 shows it counting the same "Not viewed" cases, as one more way in beside D-104's in-list signals, and not as a replacement. Both are built; the app shows the bell |
| 8 | Contacting the mother to verify (FR-023, Figure 5): S-064 has no phone number / call button. Is FR-023 still used? **Resolved (CLI-05):** no — FR-023 is Won't. | No | BA | Resolved |
| 9 | The target of "View report ›" on S-061 is S-064 (per the Report block on S-064; the spec currently uses S-064); is S-065 still needed? | No | UX/UI | Open |
| 10 | [NEEDS CLARIFICATION: How is the **responsible doctor** determined when the nurse clicks "Escalate to doctor"?] **Blocks:** `spec-ALR.md` FR-009 (who receives the high-priority notification; = ALR §10 Q19), this spec FR-019 and FR-022 (§5), BR-003 (§5.2), the Patient Assignment entity (§6), and the edge case "no responsible doctor" (§3). **What the sources say:** DBIZ2 F-099 says "assigned obstetrician", F-130 says "assigned doctor"; the wireframes (S-061, S-064) do not show a doctor being chosen; the Patient Assignment entity exists but no rule says how it is filled. **Options for the Client to choose from (the team has not chosen one):** (a) the obstetrician recorded for the mother in the hospital system; (b) a doctor assigned to the mother by the hospital inside the web tool; (c) the doctor on duty at the time of escalation; (d) every doctor account. **Team suggestion for the demo (CLI-06, not a decision):** option (d) — every doctor account sees escalated cases, so no assignment table is needed. **Also to answer:** what the system does when no responsible doctor is found; whether the nurse sees all cases or only the cases of assigned mothers. | Yes (main question resolved) | Client / Team | Resolved (D-68) — option (b): a doctor assigned to the mother by the hospital; in the MVP the assignment is seed data (DM-10), Patient Assignment is kept. **Remaining parts answered by D-96 and D-97 (proposed, 16/11/2026):** the nurse sees all cases; with no active responsible doctor, or with him Away, see BR-011 |
| 11 | Web sign-in for clinical staff (S-054, S-060): separate accounts or hospital accounts? D-01 applies only to the mother's side. Team suggestion for the demo (CLI-06, not a decision): seed accounts. Note (16/11/2026): BR-010 is enforced by the signed-in staff id; with the shared team password (D-82) this identifies the role but is not real authentication. Update (17/11/2026, Trung): the staff member enters a username and the shared password; the app looks the username up in STAFF (`role`: Nurse / Doctor) and the session keeps `staff_id` and `staff_role` (D-107, proposed). | Yes | Team / Client | Open |
| 12 | Is an internal per-case note (FR-004 "handling note") needed in addition to "Send guidance"? (Quick notes are Won't — CLI-03.) | No | Team | Open |
| 13 | Does S-064 need a list of all the mother's cases (FR-009, FR-013)? | No | UX/UI | Open |
| 14 | Is FR-022 (notify the doctor when a case is closed) still needed? **Resolved (CLI-05):** no — FR-022 is Won't. | No | Team | Resolved |
| 15 | Content of the "Guidance template" list (who writes it, which templates). Who writes: doctors only (BR-013, D-99 proposed); which templates: still open, needs clinical review. | No | Team / Client | Open |
| 16 | The DBIZ2 Doctor Usage Flow has the doctor browse the patient list directly, without the nurse. In the MVP the doctor sees the same "Cases to handle" table; does the doctor open "Not viewed" cases on their own? **Resolved (CLI-02):** the doctor's default filter is "Escalated to doctor" and he handles escalated cases only; other cases are view-only. Which escalated cases a given doctor sees still depends on Q10. | No | BA / Nurse-Clinical SME | Resolved |
| 17 | [NEEDS CLARIFICATION: A nurse and a doctor act on the same case at the same time] | No | Team / Backend | Open |
| 18 | [NEEDS CLARIFICATION: "Schedule follow-up" in FR-017: still needed, and where?] | No | Team | Open |
| 19 | Quick notes: per person or shared by the shift? **Resolved (CLI-03):** not applicable — Quick notes are Won't. | No | UX/UI | Resolved |
| 20 | Content of the notification list (S-059). | No | UX/UI | **Answered (D-109, proposed):** one line per case, the work to do first on top — the case card (mother, record number, gestational week, source, content, value + threshold label, alarm-symptom dot, waiting time) plus, for a doctor, "Escalated by Nurse {name} · {time}" from Case Status History, and for a nurse "Sent {time}". No read / unread state (DM-32): a line disappears when the case leaves the status. Chi to confirm |
| 21 | [NEEDS CLARIFICATION: Client / clinical SME to confirm the must-escalate list of BR-012 (threshold label "Above threshold"; chatbot danger flag) and what counts as a mild symptom that a nurse may close. D-98 changes D-37 and the wording of MVP v8 §5 ("closes it with guidance or escalates it").] | Yes, before Approved | Client / Clinical SME | Open |
| 22 | Duty roster: does Thu Cuc have a roster system that can be read? Until answered, availability and on-duty status are seed data (D-97). Managing the roster inside this system stays out of scope (§1). | No | Client / Backend | Open — built as seed data (18/11/2026): STAFF.`availability` and STAFF.`on_duty`, no screen |
| 27 | [NEEDS CLARIFICATION: §6 declares `availability` and `on_duty` "Required; Doctors only". The schema reads that as **required for a doctor, empty for a nurse** — `CHECK ((role = 'Doctor') = (availability IS NOT NULL AND on_duty IS NOT NULL))` (data model DM-40) — rather than NOT NULL for every row with a default. Is that the reading the data model owner wants?] | No | CLI / data model (Tâm) | Open — the build uses the conditional reading for `availability`; D-125 (proposed) makes `on_duty` required for every staff member (a nurse's shift), to be confirmed with this question |
| 23 | [NEEDS CLARIFICATION: Where does a nurse find what the doctor prescribed? The MVP has no prescription data (e-prescribing is Won't). BR-013 lets her restate only guidance texts, Doctor's instructions and the Visit conclusion.] | No | Team / Client | Open |
| 24 | [NEEDS CLARIFICATION: is the chatbot "danger" flag available on the Case (BR-012), or only on the Chat Message?] | No | ALR / BOT / CLI | **Built the second way (18/11/2026):** the flag stays on CHAT_MESSAGE (`is_risk`) and BR-012 reads it through CARE_CASE.`chat_message_id` — the option this question itself names; no new column. Open only if the team wants it copied onto the Case |
| 25 | [NEEDS CLARIFICATION: How does a nurse who is not at the screen learn about a new case?] **Inside the web, answered twice over:** D-104 puts the signal inside the list (Priority order, "Waiting" column, count on "Home (n)") and D-109 adds the bell with the same count and a list ordered by what to handle first (§10 Q5, Q20). **Still open:** alerts outside the web (SMS / Zalo, a desk-watching routine at the hospital) are not in the MVP (ALR-03) — which routine will the hospital use? | No | Client | Open |
| 26 | [NEEDS CLARIFICATION: is a Patient Assignment still active on its `valid_to` day (inclusive end), and the same for `valid_from`? The build (`specs/002-cli-core/research.md` R3) uses valid_from ≤ today ≤ valid_to (inclusive) until answered. Seed: U06's assignment ends on 27/09/2026 = seed NOW.] | No | Team | Open |
| 28 | [NEEDS CLARIFICATION: How does Thu Cuc actually share incoming work among nurses — by shift roster, by a head nurse, by ward or by patient — and who is in charge of the shift for an urgent case? D-125 proposes "take a case" plus a head nurse who assigns (BR-014, BR-015); the team must check it with nurses and a head nurse (`docs/build/user-research-plan.md`) and keep it or replace it with the hospital's process. Also: may staff open the clinical web off site or off shift (E-7), and must a reassignment be kept in a history (today only the current holder and time are stored)?] | Yes for the pilot | Team + Client | Open — built with a team working assumption (D-167, proposed): the system assigns every new case (BR-023) and keeps each reassignment in CASE_ASSIGNMENT |
| 29 | [NEEDS CLARIFICATION: the time limits of RESPONSE_RULE (BR-017) are a team draft: Urgent taken within 5 min, moving within 10 min, doctor on duty after 15 min; High 15 / 30 min; Routine 30 / 120 min. Which limits does the hospital set for a remote report, and which levels may interrupt a nurse (BR-021)?] *(D-169, proposed:)* team draft after the flow review: Urgent 5 / 15 (doctor 15), High 10 / 30, Routine 10 / 30; "handled" = guidance, escalation or closing (§10 Q39). | Yes for the pilot | Nurse-Clinical SME / Client | Open — Pending SME rows (D-130), used as working assumption G1 by D-167 (BR-024) |
| 30 | [NEEDS CLARIFICATION: the nurses' shifts in STAFF_SHIFT are seed data (day 07:00 – 19:00, night 19:00 – 07:00). What are Thu Cuc's real shifts, is there a head nurse on every shift, and how is open work handed over at shift change (BR-019)?] | Yes for the pilot | Client | Open — seed data (D-131); working assumption G2 (D-167): by day two nurses who back each other up and the head nurse, at night one nurse with the doctor on duty behind her; handover note: Q34. *(D-168, proposed:)* the seed roster is shown read-only on the roster page (FR-043); a nurse records the start of her shift (FR-044) |
| 31 | [NEEDS CLARIFICATION: do the nurses follow a mother (primary nurse) or work a shared queue, and does the head nurse assign by count, by skill or by mother (BR-022)? To be asked in the interviews (`docs/build/user-research-plan.md`).] | No | Team + nurses | Open — working assumption G3 (D-167): a mother's new case goes to the nurse who holds her open case, within the shift (BR-023) |
| 32 | [NEEDS CLARIFICATION: how many open cases may one nurse hold at the same time (BR-026)?] Team working assumption G4: 8. *(D-169, proposed:)* now counted in points (BR-026), team draft 16 — §10 Q39. | No | Nurse-Clinical SME | Open — working assumption (D-167) |
| 33 | [NEEDS CLARIFICATION: is remote monitoring done by the obstetric nurses of the ward shift, or by a dedicated remote-monitoring nurse?] Team working assumption G5: the ward nurses with the existing role Nurse, no new role. | No | Client | Open — working assumption (D-167) |
| 34 | [NEEDS CLARIFICATION: how do the nurses hand over open work today (handover book, verbal, a form), and what must the note hold (BR-025)?] Team working assumption G6: three fields per open case — current status, what was done, what is next. | No | Nurse-Clinical SME | Open — working assumption (D-167) |
| 35 | [NEEDS CLARIFICATION: how is the doctor on duty reached for a case that comes to him (BR-020, BR-024) when he is not looking at the clinical web — phone, pager, another app?] Team working assumption G7: the clinical-web banner and Notifications list, plus a phone call by the nurse; no SMS or push service (AGENTS.md §2). | No | Client | Open — working assumption (D-167) |
| 36 | [NEEDS CLARIFICATION: how long after the start of her shift is a nurse who has not clicked "Start shift" treated as absent, so that her open cases move (BR-027), and may she start her shift a little before it begins?] Team draft: 15 minutes (STAFF_SHIFT.`checkin_grace_min`); "Start shift" only once the shift has begun. *(D-169, proposed:)* the start is recorded at her first request (no click); team draft grace 10 min. | Yes for the pilot | Nurse-Clinical SME / Client | Open — Pending SME (D-168, proposed) |
| 37 | [NEEDS CLARIFICATION: Screen ID and mockup of the roster page (FR-043, `/staff/{id}/roster`).] | No | UX/UI (Chi) | Open (D-168, proposed) |
| 38 | [NEEDS CLARIFICATION: does Thu Cuc already record when a nurse starts work (time clock, sign-in book, the HIS) that this system should read instead of its own "Start shift" button (see Q22)?] *(D-169, proposed:)* no button any more; her first request is the start. | No | Client | Open — built as a button (D-168, proposed) |
| 39 | [NEEDS CLARIFICATION: (1) are the load points Urgent 3, High 2, Routine 1 and the cap of 16 points per nurse right (BR-026)? (2) Is the doctor on duty the right first holder of an Urgent case when no nurse is present, and the responsible doctor then every doctor the right next steps (BR-023, BR-024)? (3) Which channel outside the system (phone, call centre) reaches a doctor when nobody takes an Urgent case over (step 3)?] Team draft D-169. | No | Nurse-Clinical SME / Client | Open — team draft (D-169, proposed) |
| 40 | [NEEDS CLARIFICATION: (1) are 15 min (Urgent) and 30 min (High, Routine) the right time for a doctor to answer an escalated case before it goes to the head nurse (BR-028)? (2) Who chooses the backup doctor on duty, for which hours, and where is it shown — today one STAFF flag set in the data (part C: doctor roster)? (3) When neither the doctor on duty, the backup doctor nor the responsible doctor is available, is "every doctor" enough?] Team draft D-170. | No | Nurse-Clinical SME / Client | Open — team draft (D-170, proposed) |
| DM-02 | [NEEDS CLARIFICATION: is clinical staff a USER_ACCOUNT with a role, or a separate STAFF table? USER_ACCOUNT.`role` still lists Nurse / Doctor although §6 says "always Mother in the sub-app"] | Yes (resolved) | ACC / CLI (data model) | Resolved 29/09/2026 (data-model review, S1 / S4 — Tâm, Trung): separate STAFF table for Nurse / Doctor; USER_ACCOUNT holds mothers only and `role` = Mother (ACC §6 updated) |
| DM-05 | Where are notifications to clinical staff stored (high-priority notification on "Escalate to doctor", the "Notifications" button on S-061)? | No | ALR / CLI (data model) | Superseded by DM-32 (resolved 29/09/2026, data-model review): notifications to clinical staff are not stored in NOTIFICATION and there is no `staff_id`; the doctor sees escalated cases on the clinical web |
| DM-06 | [NEEDS CLARIFICATION: is the audit log a shared entity for BOT, APT and CLI?] | No | BOT / CLI (data model) | Open — default: AI_RESPONSE_LOG only; CASE_STATUS_HISTORY records case actions |
| DM-10 | [NEEDS CLARIFICATION: how are STAFF, PATIENT_ASSIGNMENT and GUIDANCE_TEMPLATE created in the MVP — entry screen, import, or seed data? (VISIT and PATIENT_CLINICAL_PROFILE: seed data, D-59)] | Yes (resolved) | HLT / CLI (data model) | Resolved 29/09/2026 (data-model review, S2 — Tâm): STAFF, PATIENT_ASSIGNMENT and GUIDANCE_TEMPLATE are seed data in the MVP (VISIT, PATIENT_CLINICAL_PROFILE: D-59); no entry screen. Responsible doctor = hospital assignment, D-68 |
| DM-12 | ALR FR-004 duplicates CLI FR-004, ALR FR-009 duplicates CLI FR-019, ALR FR-016 duplicates CLI FR-024 — which module owns each action? | No | ALR / CLI (data model) | Resolved (X-02) — ALR defines the data and status, CLI performs the action |
| DM-15 | [NEEDS CLARIFICATION: is a copy of the above-threshold guidance shown on S-028 stored with the report?] | No | ALR / CLI (data model) | Open — default: Not stored |
| DM-17 | [NEEDS CLARIFICATION: where does the gestational week shown for Symptom / Chatbot cases (CLI FR-002) come from?] | No | ALR / CLI (data model) | Open — default: Computed from the EDD at the case's `created_at` |
| DM-21 | [NEEDS CLARIFICATION: can one metric have several active instructions, and which function removes an instruction?] | No | HLT / CLI (data model) | Open — default: At most 1 active instruction per metric per mother; removal = editing `active` in CLI FR-025 |
| DM-25 | Columns without a declared type. | No | ACC / HLT / ALR / TML / BOT / APT / CLI (data model) | Resolved (X-07) — §6 declares `(TYPE; Required/Optional)` for every attribute; since 30/09/2026 this includes FAMILY_MESSAGE.`patient_id` (DM-33) |
| DM-26 | [NEEDS CLARIFICATION: what happens to a guidance template or a staff member that is removed while instructions, responses or case history still reference it?] | No | ALR / CLI (data model) | Open — default: No hard delete; references are kept |
| DM-28 | [NEEDS CLARIFICATION: `CARE_CASE.status`, `closed_at` and `closed_by` repeat the latest CASE_STATUS_HISTORY row — keep them with a rule that they always equal the latest history row, or drop them and derive the current status from the history?] | No | ALR / CLI (data model) | Open — default: Keep them; `CARE_CASE.status` = status of the latest history row, `closed_at` / `closed_by` = its time and author when Resolved (the seed checks it) |
| DM-34 | [NEEDS CLARIFICATION: CONSENT_RECORD, EMR_LINKAGE_REQUEST, REPORT_SYMPTOM, CASE_STATUS_HISTORY, PATIENT_ASSIGNMENT and FAMILY_MESSAGE have no declared identifier — composite natural keys, or surrogate ids?] | No | ACC / ALR / CLI / TML (data model) | Open — default: Composite natural keys: (`user_id`, `accepted_at`), (`user_id`, `requested_at`), (`report_id`, `symptom`), (`case_id`, `status`), (`patient_id`, `valid_from`), (`patient_id`, `created_at`) |
| DM-39 | [NEEDS CLARIFICATION: CARE_CASE.`patient_id`, STAFF_RESPONSE.`responder_role`, CASE_STATUS_HISTORY.`role` and HEALTH_METRIC_RECORD.`metric_group` repeat values that can be derived (the report / message owner, STAFF.`role`, the metric) — keep them with a consistency rule?] | No | ALR / CLI / HLT (data model) | Open — default: Keep them as declared; the seed checks that each equals its source |

*Missing numbers are closed questions; numbers are not reused so that references stay valid.*

## 11. Traceability to DBIZ2

| Spec section | DBIZ2 source | Location |
|---|---|---|
| 1. Purpose | MVP v8 §5 "Nurse Triage & Alert Verification", "Doctor Escalation & Follow-up"; D-18, D-24, D-28, D-29, D-37 | `Group-A_MVP_Scope_v1.1.docx` (MVP Scope Session 1, outside the package); `docs/decisions.md` (Decision log) |
| 4.1 Usage flow | (a) Doctor / Nurse usage flows; (b) wireframe — not DBIZ2 | sheet `Schematic2`, Figure 3; `screens/img/S-061.png`, `S-064.png`, `S-061D.png`, `S-064D.png` |
| 4.2 Sequence | Figures 5, 8 (Figure 9 for reference; "Provide Consultation" = FR-024, FR-025 — D-58) | sheet `Schematic2`, image46.png, image39.png |
| 5. Functional requirements | Function List (FR-001 – FR-023); FR-024, FR-025 new | sheet `FL&Cost1`, rows 55–71, 98–99, 128–130, 138 |
| 7. Screens | Screen List | sheet `ST`, rows 54–69 |

---

## Completion checklist

- [x] Every subfunction of this module in the DBIZ2 Function List appears as an FR row. (23/23; FR-012 Won't (D-49); FR-011 Won't (CLI-03); FR-018, FR-022, FR-023 Won't (CLI-05); FR-024, FR-025 marked as not in DBIZ2)
- [x] Every Input and Output field has a type and a required flag, or is marked `[NEEDS CLARIFICATION]`.
- [x] Every Mermaid block renders without an error.
- [ ] Every node and arrow in the Mermaid flow exists in the original DBIZ2 diagram — §4.1(a) and §4.2 are taken from DBIZ2; §4.1(b) is drawn from the wireframe. — checked by Tâm The §4.1(a) flowchart labels and the §4.2 lifelines ("Nurse" / "Doctor" → software components) were changed after the check of 17/09/2026 — Tâm to re-check.
- [x] At least one business rule is written that is not visible in any diagram. (BR-002 – BR-008)
- [x] Every screen this module touches (that has a mockup) is listed with an existing Screen Spec file (§7.1).
- [x] Success criteria contain no technology words.
- [x] Open questions list every point still open (responsible doctor, web sign-in, nurse default filter, guidance templates, S-065).
- [x] The traceability table points to real rows/sheets/figures.
- [x] v1.9.1-draft: screen specs S-061 and S-064 updated for the Nurse; S-061D and S-064D added for the Doctor (D-103 – D-106 proposed).
- [x] v1.9.2-draft: one page per screen with role views, sign-in and route rules recorded (D-107 proposed, from Trung's answers of 17/11/2026).
- [ ] v1.9.0-draft / v1.9.1-draft: D-96 – D-99 and D-103 – D-107 confirmed by the Client / clinical SME (§10 Q21) and the decision numbers checked against `docs/decisions.md`; diagram §4.1(b) re-checked by Tâm.
- [ ] v1.14.0 (D-168, proposed): reviewed by Tâm (spec) and Chi (decision, labels, Screen ID — §10 Q37); grace minutes confirmed by the Nurse-Clinical SME (§10 Q36).
