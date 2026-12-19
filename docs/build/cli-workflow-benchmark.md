# Clinical web work flow (CLI) compared with clinical work-distribution software

Written by Sang on 19/12/2026 against branch `sang/lecturer-review` (`7b1a705`). Purpose: check the case flow of
D-125 (one nurse per case, head nurse, urgent banner) against how software used by nurses and doctors divides work,
and list the gaps. Everything here is a **team analysis from public material**, not a decision: the gaps feed
spec-CLI §10 and the user interviews of `docs/build/user-research-plan.md`. The sources are mostly vendor documents
and a few studies; none was tested by the team.

## 1. The flow as built (code, not the spec)

| Step | Who | What the code does | Where |
|---|---|---|---|
| A case is created | System | A report or a "Connect to nurse" from the chatbot makes a CARE_CASE "Not viewed" | ALR FR-020, FR-021 |
| Level | System | Urgent = alarm symptom, chatbot danger flag or severe-range value; High = above / below threshold (THRESHOLD_RULE); Routine = the rest | `queue.level_of` |
| Push | System | Banner on every clinical-web page: Urgent and High cases nobody took; the list refreshes every 60 s | `queue.urgent_summary`, `staff_base.html` |
| Take | Nurse on shift | "Take case", or the first action on a free case, makes her the owner (`claimed_by`); other nurses can only look | `actions._claim`, `nurse_blocked` |
| Assign | Head nurse | Gives or moves an open case to a nurse on shift; the banner also shows free cases waiting ≥ 30 min | `actions.assign` |
| Close | Owner nurse | Only Routine cases, and only after guidance was sent to the mother | `actions.allowed`, BR-012, D-123 |
| Escalate | Owner nurse | Required for Urgent / High; the system picks the doctor: responsible → on duty → every doctor | `actions.route_to` (BR-011) |
| Doctor | Doctor | Sees his mothers (and an Away doctor's while on duty); guidance, close, doctor's instructions; after 30 min without a doctor's answer the doctor on duty is told too | `actions.receivers` |

## 2. How the reference software divides work

| Pattern | Seen in | What it means |
|---|---|---|
| **Shared pool, first to act takes it** | Epic In Basket pools: once the member handling a message signs it or marks it done, it leaves the other members' In Baskets; filter "Not Taken By Others" ([U. Iowa Epic support](https://epicsupport.sites.uiowa.edu/node/1801)). An RN reads the practice pool first and routes each message on ([Epic](https://epic.com/epic/post/teams-tackle-patient-messages-together-saving-time-for-providers), [AAFP](https://www.aafp.org/fpm/2023/0700/patient-messages)) | The same idea as "Take case" |
| **Timed escalation tree** | Vocera: first delivery to the primary nurse, secondary nurse or the whole unit; after the *Response Time* without acknowledgment the alarm goes to the next step; any acknowledgment stops it; reminders and retries ([Vocera admin help](https://pubs.vocera.com/vam/vam_2.2.5/help/vam_admin_help/topics/vam_configalarmescalations.html)). TigerConnect: unanswered messages escalate after a set time, by role or person, on several levels ([TigerConnect](https://tigerconnect.com/features/)) | A time limit per level, then the next person, automatically |
| **Work sent to a role, not a person** | TigerConnect: staff opt into a role for their shift and **inherit every message sent to it**, so nothing is lost at handoff ([roles overview](https://tigerconnect.com/wp-content/uploads/2021/09/TCCPPro-Overview-Roles.pdf)); a role can be one person, such as the Charge RN ([UTHSC guide](https://www.uthsc.edu/comc/gme/documents/hpp-secure-chat-optimization-9-14-2021.pdf)) | Ownership follows the shift |
| **Routing by patient assignment** | Vocera "primary nurse", TigerConnect "by patient or room assignment" ([Stryker](https://www.stryker.com/us/en/acute-care/products/vocera-engage.html)) | The mother's own nurse gets her alerts first |
| **Charge nurse assigns by workload** | Acuity tools (Clairvia, HealthStream) score each patient from the record so the charge nurse balances workload and skills; acuity changes during the shift ([AACN](https://www.aacn.org/nursing-excellence/nurse-stories/acuity-based-staffing), [PMC8402942](https://pmc.ncbi.nlm.nih.gov/articles/PMC8402942), [army.mil](https://www.army.mil/article/227679/improving_inpatient_care_with_mhs_genesis)) | The assigner sees who has how much |
| **Central RPM nurse team, then the physician** | Remote-monitoring programmes: alerts go to a central RN team on a web console, the RN escalates to physicians ([JMIR Med Inform 2025](https://medinform.jmir.org/2025/1/e66066)); postpartum blood-pressure programmes route abnormal readings to the team by predefined algorithms, severe range SBP ≥ 160 or DBP ≥ 110 ([RI cost analysis](https://www.rilegislature.gov/senators/SenateComDocs/2026%20Health%20and%20Human%20Services/S2871%20Dr.%20Alisse%20Hauspurg%20AHA%20Cost%20Analysis%20SMBP.pdf), [Baystate](https://www.baystatehealth.org/news/babyscripts), [PubMed 31503166](https://pubmed.ncbi.nlm.nih.gov/31503166/)) | The same two-tier shape as nurse → doctor |
| **Alert fatigue is the main risk** | Tiered alerts; only critical ones interrupt, go to a named person, carry an acknowledgment deadline and escalate; measure median time to acknowledge ([Onix](https://health.onix-systems.com/insights/rpm-alert-fatigue-design/)); AAMI warns that sending every unanswered alarm to one charge nurse can overload her ([AAMI](https://www.aami.org/docs/default-source/foundation/alarms/bit/2017horizons_secondary_notification.pdf)) | Few interruptions, each with an owner and a clock |
| **Handoff of open work at shift change** | Shift-change checklists and EHR handoff features; missed pending tasks when handoff is only verbal ([MHA](https://community.mha.org/blogs/amy-lorenz1/2021/05/21/nursing-shift-change-reporting-tool), [Cleveland Clinic](https://consultqd.clevelandclinic.org/initiative-focuses-on-shift-changes-as-the-most-crucial-hours-of-the-day)) | Open cases must change hands explicitly |

## 3. Comparison

| Topic | Reference software | Mẹ & Bé 360 now | Verdict |
|---|---|---|---|
| One owner per item | Pool + "taken by others" | "Take case", `claimed_by` | **Matches** |
| Levels | 3 – 4 tiers, only critical interrupts | Urgent / High / Routine; banner for Urgent + High | **Matches**; High also in the banner may be too much (alert fatigue) |
| Two tiers nurse → doctor | Central RN team, then physician | Nurse, then doctor picked by BR-011 | **Matches**, and the doctor fallback is automatic |
| Risky items cannot be closed by the first tier | Algorithms by condition | BR-012: only Routine, and only after a reply | **Matches** |
| Time limit per level | Response Time per alarm level, in seconds to minutes | One limit, 30 min (ALR SC-001), for every level, only for free cases and only to the head nurse | **Gap G1** |
| Escalation chain for the nurse tier | Primary → secondary → charge nurse, automatic | Banner for everybody; head nurse sees free cases ≥ 30 min | **Partly** |
| Taken but not progressing | The escalation keeps running until acknowledged / done | A taken case leaves the banner; if its nurse does nothing, nobody is told | **Gap G2** |
| Shift change | Role inherits the messages; handoff checklist | `on_duty` is a fixed flag in the seed; a nurse off shift still owns her cases and others see "taken" until the head nurse moves them; no "hand back" | **Gap G3** |
| Continuity per patient | Primary nurse by patient assignment | Ownership per case; a mother's next case may go to another nurse | **Gap G4** |
| Workload for the assigner | Acuity and case counts per nurse | Assign form lists names only | **Gap G5** |
| Delivery | Handheld / phone push, reminders, retries | Page banner, 60 s refresh, no sound or phone | **Gap G6** (out of the MVP stack) |
| Measuring | Median time to acknowledge, share past the limit | Measures page: response time against SC-001 | **Partly**: no "time to take" |
| Head nurse overload | AAMI: one charge nurse cannot take every escalation | Every late free case goes to one head nurse | **Risk**, low at demo volume |

## 4. Proposed changes (built on 19/12/2026 as D-130 – D-132, proposed; G6 phone / Zalo not built)

| # | Change | Size | Needs |
|---|---|---|---|
| G1 | Time limit per level from data, not code: for example Urgent 5 min, High 15 min, Routine 30 min to be taken | Small: a setting table, one query | SME values (a new spec-CLI §10 question, next to Q28) |
| G2 | A taken case with no action within the level's limit returns to the head nurse's banner ("taken, no progress") | Small | G1 |
| G3 | "Hand back" for the owner; at shift end her open cases go back to the pool or to the head nurse; on-shift status from a roster, not a seed flag | Medium | Thu Cuc roster rules (E-7) |
| G4 | Prefer the nurse who already owns another open case of the same mother; show "her nurse" on the case | Small | Interviews: do nurses follow a mother or a queue? |
| G5 | Show open cases per nurse (by level) in the assign form | Small | — |
| G6 | Sound / browser notification for Urgent, and later the TCI staff app or Zalo | Medium – large | Hospital IT, privacy review |
| M | Measure "time to take" next to "time to first response" | Small | — |

Questions for the interviews: added to `user-research-plan.md` §3.2 (questions 7 – 9) and spec-CLI §10 Q29 – Q31.

## 5. What was built (19/12/2026)

| Gap | Built | Decision |
|---|---|---|
| G1 | RESPONSE_RULE (take, act, doctor take-over, interrupts per level), Pending SME | D-130 |
| G2 | Head nurse banner: "not taken in time" and "taken, no action in time" | D-130 |
| G3 | STAFF_SHIFT roster; "Hand back"; a case whose nurse left her shift is free; head nurse, then doctor on duty, answers for a free case; the doctor on duty takes over a late Urgent case | D-131 |
| G4 | Shared queue, "her nurse today" hint, her nurse first in the assign form; skill-based assignment out of scope | D-132 |
| G5 | Open cases per nurse (and urgent ones) in the assign form | D-130 |
| G6 | Only the in-browser part: page-title count and a sound the staff member turns on, Urgent only | D-130 |
| M | "Taken by a nurse" p50 / p95 and, per level, the share taken within the limit | D-130 |
