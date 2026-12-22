# Data model: D-170

- STAFF.`backup_on_duty` BOOLEAN (INTEGER 0/1, default 0) — doctors only, never with `on_duty` (`ck_staff_backup`).
- CASE_ASSIGNMENT.reason + "Doctor overdue" (staff = the head nurse), "Backup doctor" (staff = the backup doctor on duty).
- `ck_assignment_by`: `assigned_by` also allowed for "Doctor on duty" and "Backup doctor" (the head nurse who gave it on).
- For an escalated case a doctor row also sets CARE_CASE.`assigned_doctor_id` (empty for "All doctors").
- No new table. See `data/data-model-MB360.md` §6 STAFF, CASE_ASSIGNMENT, §8.
