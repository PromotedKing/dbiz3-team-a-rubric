# Research: D-164

**R1 — Reminder interval.** The canvas reminds Urgent every 5 min and hands on at 15, High and Routine every 10 min and
hands on at 30. These are RESPONSE_RULE `take_within_min` and `act_within_min` of each level (team draft, Pending SME).
Decision: interval = `take_within_min`, last moment = `act_within_min`; no new column. Rejected: a `remind_every_min`
column (a data change for a value the table already holds).

**R2 — Start of the reminder clock.** BR-024 counts the act limit from the case's creation, or from the latest restart
row (R15 of D-162); BR-028 from the escalation or the latest move to a doctor. Decision: reminders count from the same
start, so the last reminder comes one interval before the case moves on. The canvas text "5 minutes after you took it"
is shown as "reminder {k}" with the time left, which stays true whatever the start.

**R3 — Where the reminder runs.** The team chose "in the page" (22/12/2026). Decision: the server writes, for each case
the viewer holds and has not handled, `data-remind-*` attributes (start, interval, last moment, level, interrupts, server
time); `staff.js` works out the next reminder from the server time and shows it; "Seen" stores the reminder number in
`sessionStorage`, so a reload or the minute refresh does not show it again. Without JavaScript nothing pops up (the bar
and "reminded {n} times" on the list still show it).

**R4 — "Due soonest".** Decision: the deadline of a row is (a) not acknowledged: assignment time + `take_within_min`;
(b) acknowledged, not handled: limit start + `act_within_min`; (c) escalated, held by a doctor and not answered: BR-028
window start + `act_within_min`; (d) waiting for the head nurse: window start + `take_within_min`; none otherwise. Rows
sort by deadline, none last, then by priority.

**R5 — Amber on the bar.** The canvas turns the bar amber at "≤ 10 min". Decision: amber once no more than
`take_within_min` of the level is left (10 min for High and Routine, 5 for Urgent): at most one reminder left. No
hard-coded number.

**R6 — Undo on Assign cases.** Decision: the form waits 5 seconds with "Assigning to {name} · Undo" before it is sent;
Undo cancels the send, so nothing is written and nothing needs undoing on the server. Without JavaScript it is sent at
once (as today). Rejected: a server "undo" (a new action and audit rows for a misclick).

**R7 — The given-away page.** A doctor who opens a case given to another doctor is still refused (403, BR-010); the
page says who has it and since when (latest CASE_ASSIGNMENT row to a doctor), with a link to his list.

**R8 — Demo replay.** The demo build replays past events of nurse Trần Thị B, who has not started her shift today;
each replayed handler called `settle`, which wrote "Absent" and "Doctor on duty" at once, once per step. Decision:
`settle` writes nothing while `actions.replaying()`; the first request afterwards writes what is due at real time.

**R9 — Roster for nurses.** The canvas nurse menu has no roster; FR-043 says every staff member sees it. Decision: the
menu follows the canvas, the page stays open to everyone and the Overview links to it.
