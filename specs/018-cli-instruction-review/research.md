# Research: D-175

**R1 — One save, all or nothing.** Every choice is checked before the first write, then written in one transaction. A refused
Stop therefore cannot leave a half-saved review.

**R2 — Two screens open at once.** A choice names the instruction (`flag_id`), not the metric. If that row is no longer
active, the save answers 409 and writes nothing.

**R3 — An edit that changes nothing** is a Continue: a new row for the visit, no notice.

**R4 — The form of the case page** stays and uses the same function, so both ways follow BR-030.

**R5 — Who may open the review.** BR-010, or a doctor an **open** case was given to. A closed case gives no access.

**R6 — "Outside the threshold"** covers above and below (low blood glucose), as elsewhere in the clinical web.

**R7 — Too old** is read from the routine check-ups Home already shows (`visit_plan.CONTACTS`, D-129), not from a new number of
days. It counts from the assigned date, so Continue clears it. The first check-up is left out, as in D-160.

**R8 — Clinical choices** (who, time limit, reason for Stop): sources and limits in `docs/build/adr-instructions-per-visit.md`.
