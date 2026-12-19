# User research plan — interviews with mothers, nurses and doctors

Answers the first P0 point of the lecturer review of 09/12/2026: the team assumed the business process instead of asking
the people who live it. This page is the kit for going out ("đi ra ngoài"): who to meet, what to ask, what to bring back
and which decisions the answers confirm or overturn. Owner: Sang for the team. Status: **plan — no interview done yet.**
No answer in this repository may be made up: a finding is written only after a real interview.

## 1. Who to meet

| Group | How many | Where | Why |
|---|---|---|---|
| Pregnant women, any trimester | 5 – 8 | antenatal clinic waiting area (Thu Cuc, or Bệnh viện Phụ sản Hà Nội with permission), family and friends | Problem and value of the app |
| Women who gave birth in the last 12 months | 3 – 5 | same, online groups with the admin's consent | What they would have needed looking back |
| Nurses / midwives of an antenatal or maternity ward | 3 – 5 | the hospital, with the ward's agreement | How incoming work and urgent cases are handled today (D-125) |
| Head nurse of a ward | 1 – 2 | the hospital | Shifts, assignment, escalation, accountability (D-125) |
| Obstetricians | 2 – 3 | the hospital | Escalation, what a doctor wants to receive, visit schedule (D-129), thresholds (D-123) |

Ask the hospital first; go through its staff office, not straight to the wards. Students say who they are and that the
answers are for a course project.

## 2. Rules for every interview

- Spoken consent at the start; anyone may stop at any time.
- **No personal data in notes or in the repository:** no name, phone number, record number, photo of a face or of a screen with patient data. Write "Mother 3, week 28" or "Nurse 2, 6 years on the ward".
- Record audio only with explicit consent, keep it off the repository and delete it after the notes are written.
- Ask about what they **did** last time, not what they would do ("Tell me about the last time…").
- Do not show the app before the problem questions are done; show it at the end and watch, don't explain.

## 3. Questions

### 3.1 Mothers (30 min)

1. Tell me about your last antenatal visit: how did you book it, how did you know when to go?
2. Between visits, what did you measure or watch at home? Where did you write it down? Did anyone look at it?
3. The last time something worried you (a pain, bleeding, the baby moving less): what did you do, whom did you call, how long until someone answered?
4. Where do you read about pregnancy? Which sources do you trust, which not? Have you asked a chatbot?
5. What did the hospital send you after a visit (results, advice)? What did you do with it?
6. *(App shown at the end)* Ask her to enter her weight and to report a symptom; note where she hesitates.

### 3.2 Nurses and the head nurse (30 – 45 min)

1. When a patient calls or a result comes in, how is it decided **which nurse** handles it? Is there a roster, a person in charge of the shift, a board?
2. Tell me about the last urgent case: who saw it first, how, how long until a doctor was told, who was responsible?
3. What happens if nobody picks something up? Who notices, who chases?
4. How do you hand over at the end of a shift?
5. Who may look at patient data, from where (home, own phone), outside working hours? What does the hospital forbid?
6. *(App shown at the end)* "Take case", the head nurse's "Assign", the urgent banner: would this fit your shift, what is missing, what is wrong?
7. For a remote report, how soon must it be taken and acted on, for each level (urgent, high, routine)? Which ones may interrupt you while you are with a patient, and how (sound, phone)? (D-130, CLI §10 Q29)
8. What are the real shifts, is there a person in charge on every shift (also at night), and what happens to open work at shift change? (D-131, §10 Q30)
9. Do you follow the same mothers, or take what comes from a shared list? When the head nurse gives out work, does she go by count, by skill or by mother? (D-132, §10 Q31)

### 3.3 Doctors (20 – 30 min)

1. When a nurse escalates a pregnant woman to you today, how does it reach you, and what do you need to see first?
2. Which visits does a normal pregnancy have at this hospital (weeks, tests)? Who books the next one?
3. Which home measurements matter to you between visits, and which are noise?
4. Which of the app's thresholds (D-123) and the routine schedule (D-129) would you change?

## 4. What to bring back

One note per interview in `docs/research/` (create it when the first note exists), using this frame:

```
Interview N · group · date · interviewer · consent: yes
Context (no personal data):
What they did (facts, quotes in Vietnamese):
Pains / workarounds:
Reaction to the app (task, where they hesitated):
Which decision this supports or contradicts: D-xx — supports / contradicts / unclear, why
```

After the interviews: one synthesis page with the patterns, then a team meeting (the lecturer's point 9) that keeps,
changes or drops each proposed decision below, recorded in `docs/decisions.md`.

## 5. Decisions the interviews must test

| Decision | Hypothesis to test | Changes if contradicted |
|---|---|---|
| D-125 | Nurses on a shift would take cases one by one, a head nurse assigns and chases; one person answers for a case | spec-CLI BR-014 – BR-016 (e.g. assignment by roster or ward instead) |
| D-130 | Time limits per level and "only urgent interrupts" match the hospital's practice | RESPONSE_RULE values (spec-CLI BR-017, BR-021) |
| D-131 | Shifts are fixed day / night blocks with a person in charge; the doctor on duty is the last step for an urgent case | STAFF_SHIFT, spec-CLI BR-018 – BR-020 |
| D-132 | Nurses work a shared queue; continuity with a mother helps but is not a rule | spec-CLI BR-022 |
| D-125 E-7 | The hospital limits clinical access to its network, devices and shift hours | hosting and sign-in design |
| D-126 | A mother booking from Mẹ & Bé always wants an obstetrician | spec-APT BR-004 |
| D-127 | After entering a value she wants to know what it means and what to do next | spec-HLT BR-008 |
| D-129 | The hospital follows a fixed routine schedule by week that the app can show | spec-APT BR-005, `visit_plan.py` |
| D-119 | Mothers trust a chatbot answer that names its source | spec-BOT FR-016 |
| PRD core | Mothers want to report home measurements to the hospital between visits at all | PRD problem statement |
