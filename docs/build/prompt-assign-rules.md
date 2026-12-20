# Prompt: case assignment rules after the flow review (D-141, part A)

Người phụ trách nhánh: **Trung** (`trung/auto-assign`, đã kéo lên gồm D-140 @ `7f42785`). Nguồn: buổi rà soát luồng
Bà mẹ – Y tá – Bác sĩ ngày 20/12/2026 (file làm việc ngoài repo, bản v24), với góp ý của các thành viên (Ánh và ba
thành viên khác) và các lựa chọn của Trung: #2, #4, #5, #6, #7, #8, L1 – L4, c, j1, k-B, S1 – S9.

Phần A chỉ sửa các quy tắc giao ca đã có (D-139, D-140): không mở rộng phạm vi MVP. Phần B (bộ hẹn giờ chạy nền,
nhắc lại, tin nhắn cho bà mẹ) và phần C (điều dưỡng trưởng xếp lịch, lịch bác sĩ, nút Bận, điều dưỡng trưởng dự
phòng, 3 ca 8 tiếng, tối thiểu 2 y tá mỗi ca, ca ở bác sĩ quá hạn) là các lát sau.

Cách chạy (Trung chọn 20/12/2026): **một mạch** từ giai đoạn 0 đến 5, chỉ dừng khi AGENTS.md bắt buộc. Các cách hiểu
agent tự chọn được ghi ở cuối file này và trong build-log, Trung duyệt một lần ở cuối.

```text
Read AGENTS.md first and follow it. Work on branch trung/auto-assign only. Answer me in Vietnamese.

CONTEXT
D-139 (proposed) gives every new case to one nurse present and moves it by itself when nobody acknowledges it.
D-140 (proposed) makes a nurse present only after "Start shift" and marks her absent past a grace. The team's flow
review of 20/12/2026 found gaps: at the change of shift no nurse has started yet, so a case reaches nobody; a nurse
who forgets "Start shift" is blocked; an acknowledged case never moves even when nobody acts on it; an urgent case
with no nurse present is only "allowed" to the doctor on duty, never given to him; load ignores how heavy a case is.
This slice (D-141, proposed) changes the assignment rules only. Decided by Trung — do not reopen:

A1 Start of shift is automatic (#6 B): the first clinical-web request or action of a nurse on shift who has neither
   started nor ended this time on shift records her start (STAFF_PRESENCE On). No "Start shift" button; she is never
   blocked for not having started. Past `checkin_grace_min` (now 10 min, S4) without a request she is absent (BR-027
   unchanged). A late nurse works normally at once (L1); the cases that moved stay where they are (L2); the banner
   line goes (L3); her lateness stays visible to the head nurse (L4).
A2 Nobody present (#2): a case that is not Urgent goes to a nurse on the roster — on shift, not started yet, not
   past the grace — chosen the same way; nurses present always come first.
A3 Urgent case, no nurse present (#7): it is given to the doctor on duty (mandatory, not "may take over"); if he
   does not take it over within the Urgent take limit, or passes it on ("Pass to another doctor"), it goes to the
   mother's responsible doctor when available, else every doctor may take it; a nurse who becomes present before a
   doctor took it over gets it. Step 3 (a channel outside the system) waits for the hospital.
A4 Load in points (#5): each open case counts by level — Urgent 3, High 2, Routine 1 (S5) — and the cap is 16 points
   (S6). Both are configuration, Pending SME.
A5 Limits (#4, S1 – S3): Urgent — backup 5 min, head nurse 15 min; High and Routine — backup 10 min, head nurse
   30 min. "Handled" = guidance sent, escalated or closed; "Acknowledge" alone does not stop the clock (4b), so an
   acknowledged case nobody acts on still moves. Step (a) stays once per case (#8 A).
A6 After the head nurse (v23 limits): she gives the case to someone within the take limit (5 / 10 min) or the system
   reassigns it — Urgent to the doctor on duty; a nurse she gives it to has the take / act limits again from that
   moment, else it comes back to her ("again").
A7 No head nurse present (j1): at step (b) a case that is not Urgent is reassigned by the system to another nurse
   present with the lowest load; Urgent goes to the doctor on duty. Only one nurse present (c): the doctor on duty is
   her backup.
A8 End shift (k-B): her open cases go to a nurse present, else to a nurse on the roster of the next shift, with her
   note; when nobody is on the next shift she cannot end it and is told to call the head nurse.
A9 Out of this slice: reminders every 5 / 10 min and the background timer (#9, part B), the mother's message (g, part
   B), roster editing, doctors' roster and "Busy", backup head nurse, 3 × 8 h shifts, two nurses per shift, overdue
   escalated cases (part C). Clinical safety unchanged (AGENTS.md rule 7): limits, weights and caps come from
   RESPONSE_RULE / STAFF / STAFF_SHIFT only.

PHASES (one run; stop only where AGENTS.md says so)
0 This file. 1 Decision D-141 + spec-CLI v1.15.0 + data model + labels. 2 Schema + seed generator (never a CSV by
hand). 3 Spec Kit snapshot specs/015-cli-assign-rules, plan, tasks. 4 Tests first, then code. 5 Full suite (no new
failure), start_feature --check, generate_seed --check, check_data_model, walk the app, build-log, full diff.
```

## Readings chosen by the agent (Trung reviews them at the end)

| # | Reading | Why |
|---|---|---|
| R1 | Any clinical-web request of the nurse counts as "đăng nhập hoặc thao tác" — opening a page (the roster page too) or posting an action. The staff picker page does not. | The app has no separate login event: the URL names the staff member (D-107). |
| R2 | The backup step (a) counts from the current assignment (as in D-139); the head-nurse step (b) counts from the creation of the case. | 4a ties the backup to the first reminder of the holder; 4b names the creation for 15 / 30 min. |
| R3 | The clock starts again for the new holder after a move by the head nurse ("Head nurse"), by the system ("Reassigned"), at a shift end and after an absence: acknowledge within the take limit and send guidance within the act limit, counted from that move. Not after "Hand back" or the backup move. | A6 for the head nurse; a handover or an absence is the same situation (a nurse who did not cause the delay). Hand back must not reset the clock. |
| R4 | "Handled" since a move = a STAFF_RESPONSE sent at or after it; escalating or closing ends the case's nurse stage anyway. | 4b. |
| R5 | Doctor steps are CASE_ASSIGNMENT rows: "Doctor on duty" (staff = the doctor on duty), "Responsible doctor" (staff = that doctor), "All doctors" (no staff). The doctor accepts with the existing "Take over" (the case is escalated to him); his limit is the Urgent take limit (5 min, S3). | Reuses BR-020 and the history page; no new status. |
| R6 | "Pass to another doctor" records who passed it (assigned_by); no free-text reason. | No column for a reason; the history shows who and when. |
| R7 | The system's reassignment (A6, A7) leaves out the head nurse and the nurse who held the case before. | Giving it back to the nurse who let it wait would not help. |
| R8 | "Only one nurse present" (A7, c) = no other nurse present, the head nurse included. With the head nurse present the backup step is skipped and the head nurse gets the case at step (b), as in D-139. | c speaks of the backup and the head nurse steps; the head nurse is a second person. |
| R9 | The cap is reached when her load is at or above 16 points; "over the cap" (banner) when above. | S6 "đã đủ 16 điểm bị bỏ qua". |
| R10 | Lateness (L4) is shown on the roster page next to "Present": "{n} min late" when her start came after the grace. Nothing new is stored: the On row's start already records it. | L4 "lịch sử ghi lại"; the On row is the record. |
| R11 | End shift is refused only when no other nurse is present or on the roster now **and** none is on shift at the end of her time on shift. "Báo điều dưỡng trưởng" is the message telling her to call the head nurse; nothing is stored. | k-B; no notification table for staff. |
| R12 | The seed's head-nurse assignments of C9 and C10 move from 09:50 to 09:55, so that at the demo clock (10:00) B still holds both, unacknowledged, inside her new 10-minute limit. | Keeps the demo and the tests' starting state; changed through `generate_seed.py`. |
| R13 | `STAFF.max_open_cases` is renamed `max_load` (points, nurses only, 16). | A4: the cap is in points. |
