# Research: a case a doctor does not answer in time (D-142, part A)

Trung's answers of 21/12/2026 are not reopened. Each reading says how a rule is built where the spec leaves a choice.

## R1 — "Handled"
A STAFF_RESPONSE of the case with `responder_role` Doctor sent at or after the anchor, or closing the case (it leaves
"Escalated to doctor"). Taking it over alone does not count. A nurse's response does not count (the doctor must answer).

## R2 — The anchor
The latest "Escalated to doctor" row of CASE_STATUS_HISTORY (the nurse's escalation or a doctor's take-over), or a later
CASE_ASSIGNMENT doctor row ("Doctor on duty", "Backup doctor", "Responsible doctor", "All doctors") written for the
escalated case — whichever is latest. The limit is `act_within_min` of the case's level.

## R3 — "Doctor overdue"
One CASE_ASSIGNMENT row naming the head nurse present. CARE_CASE.`claimed_by` (the nurse who escalated) and
`assigned_doctor_id` do not change until the case is given on; the doctor keeps acting on it, and his answer in the
meantime ends the head nurse's part (the row stays in the history).

## R4 — Who gets it
"The late doctor" is CARE_CASE.`assigned_doctor_id` when the case went to the head nurse. Order: the doctor on duty
(on duty, Available) when not the late doctor; the backup doctor on duty (Available) when not the late doctor; the
mother's responsible doctor when Available and not the late doctor; else every doctor. Only the doctor who just let it
run late is skipped, so a case may come back to a doctor who was late before.

## R5 — Every doctor
Reason "All doctors", no staff, CARE_CASE.`assigned_doctor_id` empty: every doctor receives it (as BR-011 step 4).

## R6 — The head nurse's window and the system
`take_within_min` of the level from the "Doctor overdue" row; then the system gives it on by R4 with no `assigned_by`.
With no head nurse present when the doctor's time runs out, the system gives it on at once (no "Doctor overdue" row).

## R7 — A case escalated to nobody
An escalated case with no single doctor (BR-011 step 4) follows the same clock; the late doctor is nobody, so the doctor
on duty comes first.

## R8 — What the screens show
The head nurse: a banner line per case waiting for her ("A doctor did not answer this case in time: give it to another
doctor"), and on the case page the button "Give to another doctor" with the minutes left. Everyone: the history labels
"Doctor did not answer in time" and "Backup doctor on duty". The roster page names the backup doctor on duty. Reminders
every 5 / 10 min are part B.

## R9 — Existing tests
Tests that escalate a case and read it later than `act_within_min` without a doctor's answer may see the new move; they
are rewritten only where they encode the old behaviour, each listed in the build log.
