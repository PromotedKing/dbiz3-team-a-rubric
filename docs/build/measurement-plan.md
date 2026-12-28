# Measurement plan — Mother & Baby 360

D-113 (proposed by Sang, 07/12/2026). How the team knows whether the app works after deployment, whether it does its job for mothers and staff, and how far the project has got. Source of the technical part: the DBIZ3 deck "Monitoring and Logging Standards" (Part 1, 25/11/2026) and the standards it cites (Google SRE book ch. 4 and 6, Prometheus docs, RFC 5424, OWASP Logging Cheat Sheet, W3C Trace Context, Kubernetes probes).

Everything below uses the standard library and open formats; no new dependency (AGENTS.md §2). Targets marked *proposed* are the BOT owner's proposal: **team to agree; Client to confirm the clinical ones (§3)**.

| Part | Question it answers | Where |
|---|---|---|
| §2 Service monitoring | Is the app up, fast and error-free for users right now? | `app/mb360/observe.py`, `/metrics`, `/livez`, `/readyz`, `ops/prometheus-rules.yml` |
| §3 Product measures | Is the app doing its job: are cases answered in time, does the chatbot route well, do mothers get set up and use it? | `app/mb360/kpi.py`, clinical web → **Chỉ số** (`/staff/{staff_id}/metrics`), `/metrics` |
| §4 Usability measures | The success criteria a computer cannot count | walkthrough protocol below |
| §5 Project measures | How far the spec and the build have got | `uv run tools/project_metrics.py` |

## 1. Signals and names

- **Logs**: JSON Lines on standard output, one object per event: `timestamp` (UTC, ISO 8601, ends in `Z`), `level` (DEBUG / INFO / WARN / ERROR / FATAL, RFC 5424 mapped), `service` = `mb360`, `env` (`production` on Render, `local` otherwise), `version`, `logger`, `message` (short and fixed), `request_id`, then `method`, `route`, `status`, `duration_ms`; an exception adds `error.type`, `error.message`, `error.stack`. Production level INFO; `MB360_LOG_LEVEL=DEBUG` only for a short time.
- **Request id**: `X-Request-Id` is kept when it is a plain token (letters, digits, `. _ -`, ≤ 64), created otherwise, returned in the response and written in every log line of the request. A mother or a nurse who reports a problem can be asked for the time; the team finds the request id in the log. (W3C `traceparent` is the next step if a second service is added; the chatbot runs in the same process today.)
- **Metrics** (Prometheus text format at `/metrics`, team password on the hosted app):
  - `http_requests_total{method, route, status}` — counter;
  - `http_request_duration_seconds{route}` — histogram, buckets 5 ms – 10 s, so p50 / p95 / p99 come from the buckets;
  - `process_start_time_seconds`, `mb360_build_info{version, env}`;
  - the product gauges of §3 (`mb360_*`).
  - `route` is the **route template** (`/m/{user_id}/chat`), never the path: bounded cardinality and no mother's id in a label. Unknown paths are `unmatched`, files `/static`.
- **Health**: `/livez` → 200 `{"status":"pass"}` (the process answers, checks nothing outside it, does not wait for the database lock); `/readyz` → 200, or 503 `{"status":"fail","checks":{"database": …}}`. Render's `healthCheckPath` is `/readyz` (was `/tci`, which answered 200 even with a broken database).

## 2. Service monitoring

### 2.1 Minimum standard checklist (deck p. 19)

| # | Item | State (07/12/2026) |
|---|---|---|
| 1 | JSON logs with UTC time, level, service, message, request id | Done — `observe.JsonFormatter`, uvicorn's raw access log turned off (`--no-access-log`) |
| 2 | No secrets or personal data in logs | Done — route template only; no path, query, form, cookie or header; only whitelisted extra fields. Unexpected errors log the path template and the stack (`errors.py`), never the form |
| 3 | Request id passed on and logged | Done — `X-Request-Id` |
| 4 | RED metrics per route, Prometheus names | Done — `/metrics` |
| 5 | One golden-signals dashboard with p50 / p95 / p99 | Proposed — Grafana on the team's machine, queries in §2.3; the clinical web shows the product side (§3) |
| 6 | `/livez` and `/readyz` with honest status codes | Done |
| 7 | One SLO with an error budget | Proposed — §2.2 |
| 8 | Two or three symptom rules with severity and runbook | Proposed — `ops/prometheus-rules.yml`, §2.4 – 2.5 |
| 9 | Errors with stack traces in an error tracker | Partly — stack in the JSON log (`error.stack`); an error tracker (e.g. self-hosted Sentry / GlitchTip) is open |
| 10 | Written retention period per kind of log | Proposed — §2.6 |

### 2.2 SLOs and error budget (*proposed*)

| SLO | SLI (good events ÷ all events) | Target, 30 days |
|---|---|---|
| 1 Availability | requests answered without a 5xx ÷ all requests (probes and `/metrics` left out) | 99.5% |
| 2 Page speed | page requests answered within 1 s ÷ all page requests (chatbot answers left out: they wait for the LLM) | 95% |
| 3 Chatbot speed | `POST /m/{user_id}/chat*` answered within 10 s ÷ all of them | 95% |

Error budget, worked example for SLO 1: a demo month of 20,000 requests allows 0.5% × 20,000 = **100 failed requests**. If a bad deploy fails 60 on day 10, 40 (40%) are left for 20 days. Budget left: keep shipping. Budget gone: stop features, fix reliability first (Google SRE Workbook, error budget policy).

Known limit: on Render's free plan the service sleeps when idle and the first request after that waits for a cold start. Count it in SLO 2 rather than hide it; move to a paid plan if the Client needs the target.

### 2.3 Dashboard queries (Grafana or the Prometheus UI)

| Panel | PromQL |
|---|---|
| Requests/s | `sum(rate(http_requests_total[5m]))` |
| Error % | `100 * sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))` |
| p50 / p95 / p99 by route | `histogram_quantile(0.95, sum by (le, route) (rate(http_request_duration_seconds_bucket[5m])))` |
| SLO 1 budget left | `1 - (sum(increase(http_requests_total{status=~"5.."}[30d])) / sum(increase(http_requests_total[30d]))) / 0.005` |
| Care: within 30 min | `mb360_above_threshold_response_within_target_ratio{window="30d"}` |
| Chatbot routing | `mb360_chat_questions_by_intent{window="30d"}` |

### 2.4 Paging rules (`ops/prometheus-rules.yml`, *proposed*)

Few, about users, each with a severity and a runbook (deck p. 17). *Page* = users hurt now; *ticket* = fix in working hours.

| Rule | Condition | Severity |
|---|---|---|
| MB360HighErrorRate | 5xx > 2% for 10 min | page |
| MB360SlowPages | page p95 > 2 s for 15 min | ticket |
| MB360Down | `/metrics` not scraped for 5 min | page |
| MB360AboveThresholdCaseUnanswered | an above-threshold case without a staff response after 30 min (ALR SC-001) | page |
| MB360ChatbotAnswersHeld | > 20% of LLM answers held by the output check for 1 h | ticket |

The rule file uses Prometheus's own key word `alert:`. That is configuration syntax, not the clinical "Alert" of ALR BR-010; nothing of it is shown on a screen.

### 2.5 Runbooks

<a id="runbook-high-error-rate"></a>**High error rate.** Open the Render log, filter `"level": "ERROR"`, group by `route` and `error.type`. A deploy in the last hour → roll back on Render (previous deploy → Redeploy). Database errors (`sqlite3.*`) → check `/readyz`; the hosted database is rebuilt on each deploy (`render.yaml`), so a redeploy restores the sample data. Write what happened in `docs/build/build-log.md`.

<a id="runbook-slow-pages"></a>**Slow pages.** Find the route with the highest p95 (§2.3). One route only → look at its queries (most pages read the whole case list through `cli/dashboard.cases`). Every route → the one SQLite connection is busy (`serial.LOCK`): look for a long request just before; a cold start after sleep shows as one slow request, not 15 minutes.

<a id="runbook-down"></a>**Down.** Render dashboard → Events: failed build, failed health check (`/readyz` 503 → its `checks` says which), or out of memory. A missing secret is not a cause: without `GROQ_API_KEY` / `GEMINI_API_KEY` the chatbot uses the offline sample answers.

<a id="runbook-case-unanswered"></a>**Above-threshold case unanswered.** Not a software fault: a mother is waiting. Tell the nurse on duty (clinical web → case list, flag "Above threshold, not viewed", or **Chỉ số** → *Late, still without a response*). In the demo this fires on sample data; agree with the Client who receives it before go-live (open question Q-M1).

<a id="runbook-answers-held"></a>**Chatbot answers held.** `AI_RESPONSE_LOG.audit_log_entry.output_check` says which check held each answer. Many on one food or medicine → the system prompt or the example chips lead there (as on 26/11/2026, PR #66). Many "figure" → the model adds numbers to an entry; the mother saw the entry instead (D-226), so check whether the entry lacks a number mothers ask for. Changing the watch list is a BOT decision (Pending SME, §10 Q16), not an ops fix.

### 2.6 Retention (*proposed*)

| Kind | Kept | Where |
|---|---|---|
| Application log (JSON lines) | as long as the Render plan keeps logs; at most 30 days if exported | Render log stream |
| Metrics | 15 days (Prometheus default) on the team's scraper | Prometheus |
| Chatbot audit (`AI_RESPONSE_LOG`) | not decided — it holds answer text; data-model question, not changed here | database |
| Clinical records (cases, responses, status history) | hospital record rules apply — **Client to confirm** | database |

Never logged: passwords, the staff password, session cookies, API keys, the mother's name, phone, record number, health values, chat text, diary text or any form body.

## 3. Product measures

Computed from the data as it stands by `app/mb360/kpi.py`, shown on the clinical web page **Chỉ số** (7 days / 30 days / all data) and exported as `mb360_*` gauges on `/metrics` (30-day window). Counts, shares and times only; no mother is named. "Above threshold" is decided by THRESHOLD_RULE through `thresholds.evaluate`, never by a number in `kpi.py`.

| Measure | Formula | Spec | Target (*proposed*) | Owner |
|---|---|---|---|---|
| Above-threshold cases answered within 30 min | cases from an above-threshold report whose first STAFF_RESPONSE came ≤ 30 min after the case ÷ (answered + still unanswered after 30 min) | ALR SC-001 | ≥ 95% | Tâm (ALR), Trung (CLI) |
| Above-threshold cases late and unanswered | open, no response, waiting > 30 min | ALR SC-001 | 0 | Trung |
| First response time p50 / p95 (all cases, above-threshold cases) | minutes from case to first STAFF_RESPONSE | ALR SC-001, CLI SC-003 | p95 ≤ 30 min for above threshold | Trung |
| First opened by staff p50 / p95 | minutes from case to first non-System status change | CLI (triage) | p95 ≤ 15 min | Trung |
| Resolved share | Resolved ÷ cases opened in the window | CLI | watch the trend | Trung |
| Escalated to doctor share | cases that reached "Escalated to doctor" ÷ cases | CLI | watch the trend | Trung |
| Chatbot questions by route | general / lookup / nurse offer / out of scope / small talk / hospital information | BOT FR-006, FR-010, FR-012 | — | Sang |
| Answered by the chatbot | (general + lookup + small talk + hospital info) ÷ questions | BOT SC-001 | ≥ 80% | Sang |
| Declined as out of scope | out of scope ÷ questions | BOT FR-010 | ≤ 10% (higher means missing topics) | Sang |
| Nurse offer, accepted | offers ÷ questions; "Connect to nurse" ÷ offers | BOT SC-002, BR-002 | watch; low acceptance → review the offer wording | Sang |
| Answers held by the output check | held ÷ LLM answers (all time: the log has no time column); an answer replaced by its knowledge-base entry (D-226) counts as held | BOT §10 Q16 | ≤ 5% | Sang |
| Offline sample answers | answers from LocalAnswers ÷ LLM answers | BOT D-83 / D-84 | 0% on the hosted app with a key | Sang |
| Set up after agreeing | mothers with a pregnancy profile ÷ mothers who agreed | ACC SC-001 | ≥ 90% | Chi |
| Active mothers | mothers who sent a report / asked the chatbot / wrote in the diary in the window | HLT, ALR, BOT, TML | watch the trend | module owners |
| Reported what the doctor asked to watch (adherence) | mothers with an active WATCH_FLAG who reported that metric in the window ÷ mothers with an active WATCH_FLAG; *(D-175)* a metric the doctor stopped no longer counts | HLT, ALR FR (watch-flags) | watch; compare with §7 R1, R2 | Ánh (HLT), Tâm (ALR) |
| Metric reports above threshold | metric reports above THRESHOLD_RULE ÷ metric reports | ALR BR-002 | none — a clinical signal, not a goal; a jump means more sick mothers or a rule change | Tâm |

Not counted by the computer, because the app stores nothing that shows it: whether a chatbot answer was *useful* (BOT SC-001 — a thumbs up/down would be a new BOT FR and column, open question Q-M2), how often a mother opened the visit results (HLT SC-001 — page views are not stored, by design).

## 4. Usability measures (walkthroughs)

For the success criteria a computer cannot count. Five testers per round (at least 3 who never saw the app), the sample mother on a phone, the clinical web on a laptop. Record per task: **success** (done without help), **time on task**, **taps**, **errors**, and the **Single Ease Question** (1–7, "how easy was it?").

| SC | Task given to the tester | Pass (*proposed*) |
|---|---|---|
| ACC SC-001 | Open from the TCI app for the first time, agree, set up the pregnancy, reach Home | 5/5 succeed, median ≤ 2 min |
| ACC SC-002 | Open again from the TCI app | Home with no other screen, 5/5 |
| ACC SC-003 | Correct the height in the profile | 5/5 without help |
| ALR SC-002 | Say which reports are pending, viewed or resolved | 5/5 correct |
| HLT SC-001 | Find what the last visit recorded | median ≤ 30 s from Home |
| HLT SC-002 | Name the metrics the doctor asked to watch | 5/5 without prompting |
| TML SC-001 | Find what happens this week | ≤ 2 taps from Home |
| TML SC-002 | Write a diary entry with a photo | 5/5 without help |
| BOT SC-001 | Ask "how much water should I drink" and say whether the answer helps | answer in < 10 s, SEQ ≥ 5 |
| BOT SC-002 | Ask about a headache and reach a nurse | 5/5 reach the nurse offer |
| CLI SC-001 | As the nurse, pick the first case to handle | 5/5 pick the above-threshold one |
| CLI SC-002 | As the doctor, decide on an escalated case | ≤ 1 question back to the nurse |

Record results in `docs/build/build-log.md` (one entry per round) with the build's commit.

At the end of the pilot, add the anonymous satisfaction survey for mothers and for nurses / doctors: `docs/build/pilot-survey.md` (questionnaires in Vietnamese, scores by `uv run tools/survey_score.py answers.csv`).

## 5. Project measures

`uv run tools/project_metrics.py` prints, per module: FRs, FRs named by a test of that module (approximate traceability), open §10 questions, `[NEEDS CLARIFICATION]` and `[PENDING CLIENT]` markers; and for the project: decisions by status, offline chatbot routing accuracy on `tests/unit/bot_eval_set.json` and danger questions caught (must stay 100%), test functions, build-log entries, UI labels, commits and merged pull requests in the last 30 days. Read it at the weekly team meeting; the trend matters more than one number.

Baseline, 07/12/2026 (`main` at e2d2e5d + this branch):

| Module | FRs | FRs named by a test | Open §10 questions |
|---|---|---|---|
| ACC | 29 | 12 (41%) | 13 of 18 |
| HLT | 12 | 6 (50%) | 5 of 10 |
| ALR | 22 | 8 (36%) | 9 of 12 |
| CLI | 28 | 12 (42%) | 16 of 22 |
| TML | 14 | 8 (57%) | 15 of 15 |
| BOT | 12 | 7 (58%) | 9 of 16 |
| APT | 10 | 0 (0%) | 4 of 10 |

Decisions 64 decided / 27 proposed / 12 pending SME; chatbot eval set 131 of 131 routed as expected, 28 of 28 danger questions caught; 47 pull requests merged in 30 days.

*Proposed* project targets: every Must FR named by at least one test before `mvp-alpha`; no open §10 question owned by the team (only Client / SME ones); danger questions caught 100% on every pull request.

## 6. Open questions

| # | Question | Owner |
|---|---|---|
| Q-M1 | Who receives the "above-threshold case unanswered" page in a real deployment (nurse on duty, head nurse)? Is 30 min the service target for every case source or only above threshold? | Client |
| Q-M2 | Should the chatbot ask "was this useful?" (BOT SC-001)? It needs a new FR and a column in CHAT_MESSAGE. | Sang / Client |
| Q-M3 | Retention of AI_RESPONSE_LOG and of the clinical records. | Client / data-model owner |
| Q-M4 | Which monitoring backend the team runs for the demo (Prometheus + Grafana on a member's machine, or Grafana Cloud free tier). | Team |
| Q-M5 | Nurse and doctor working hours for the remote reports: is the 30-minute target the same out of hours (§7 R4)? | Client |
| Q-M6 | Should the end-of-pilot satisfaction survey follow the Ministry's survey form (QĐ 3652/QĐ-BYT), so Thu Cuc can reuse it (§7 R13)? | Client |

## 7. References: what successful programmes measure

Searched 07/12/2026. Figures are as each source reports them; vendor and press figures are marked, and none was checked against the primary paper. "Adopted" = in §2 – §5 of this plan; "Proposed" = not built, for the team and the Client to choose.

### 7.1 Remote monitoring in pregnancy and after birth (closest to this app)

| # | Programme | What it measures | Reported result | For Mother & Baby 360 |
|---|---|---|---|---|
| R1 | Penn Medicine **Heart Safe Motherhood** (US, since 2017; 27,400+ patients by 2023): two-way texts, home BP twice a day for 10 days after birth | share with a BP reading within 10 days; BP-related readmissions; complications and costs at 6 months; results by race | 90% had a BP check within 10 days vs 43% with clinic visits (IHI); 50% fewer BP-related readmissions (Penn's own release) | **Adopted**: adherence ("reported what the doctor asked to watch"). Readmissions need hospital data, not in the app → Client, after MVP |
| R2 | **WellSpan Health + Babyscripts** myBloodPressure (US, 1,260 patients, 5 hospitals, 2020–2022; MCN 2024) | engagement (≥ 7 readings); share with a critical reading | 74% highly engaged; 9% of those who logged had a critical value (press release) | **Adopted**: share of metric reports above threshold. "≥ n readings" is not used: our mothers report only when the doctor asks (D-11) |
| R3 | Postpartum RPM trial NCT05124327 | adherence, out-of-range readings, medication changes, readmission for hypertensive crisis to 6 weeks | protocol | Confirms R1 / R2; medication changes are outside the app |
| R4 | Qualitative study of postpartum remote BP (PMC13344225); maternal RPM guides (vendor) | reading-to-review time **by hour of day**; out-of-hours escalation; outreach when a patient stops sending | escalations reviewed only in working hours; weekend replies felt slow | **Proposed**: split the 30-min measure into working hours / out of hours once the Client states the rota (Q-M5) |
| R5 | Preprint on AI triage in RPM (arXiv 2603.09052) | signals per patient; signals with no defined response | threshold-only rules create too many signals | Watch cases per mother in the pilot; thresholds stay in THRESHOLD_RULE (Pending SME, D-15) |

### 7.2 Hospital patient apps and portals

| # | App | What it measures | Reported result | For Mother & Baby 360 |
|---|---|---|---|---|
| R6 | **NHS App** (England), monthly official statistics | monthly logins, distinct users, use per feature, by region and age | 62.3 M logins in Nov 2025; 14.3 M distinct users in Oct 2025; 39 M+ registered | Partly adopted ("active mothers" per feature). Logins belong to the TCI app |
| R7 | NHS maternity apps: **UCLH MyCare**, **NW London Mum & Baby**, **Baby Buddy** | downloads, monthly users, engagement by group | 97% downloaded MyCare, but engagement was not visible in routine reports; lower use by vulnerable women; Baby Buddy: no significant outcome difference | Lesson: measure use, not installs, and see who is left out. **Proposed**: after the pilot, compare use by age group and first pregnancy, never by name |
| R8 | **Epic MyChart** studies (US) | activation; messages answered within 1 and 3 business days; time to first response | 61% activated, 54% used it (250,345 adults, 2026); slower replies at practices serving underserved patients (JAMA Netw Open) | **Adopted**: set-up after agreeing (activation) and first-response time. Our 30-min target (ALR SC-001) is far stricter than portal message standards, because a report can be above threshold |
| R9 | Health app benchmarks (Alchemer 2022, 1,000+ apps, 2021 data; UXCam cross-category) | 30 / 90-day retention; DAU / MAU | healthcare apps 44% at 30 days, 36% at 90 days; cross-category day 30 about 4–8% | **Proposed** for the pilot: 30-day return rate of mothers (SESSION holds the openings) |

### 7.3 Health chatbots

| # | Source | What it measures | For Mother & Baby 360 |
|---|---|---|---|
| R10 | **CHAI** test and evaluation framework, general health advice chatbots | low-confidence trigger rate (example < 5%); escalation success rate (example > 90%) | Adopted in spirit: nurse offer rate, accepted rate, held-answer rate. **Proposed**: "escalation success" = accepted offers that became a case answered by staff |
| R11 | **Think FAST** (npj Digital Medicine 2024) | experts review a sample of real conversations for Fidelity, Accuracy, Safety, Tone; continuous safety monitoring | **Proposed**: each month a nurse and the BOT owner score 20 random general answers (no name shown) on F / A / S / T and record it in the build log |
| R12 | **Ada** symptom checker studies (BMJ Open 2020, Ada-led; JMIR 2022, 2024; Which?) | condition accuracy, safety of urgency advice, missed red flags | Lesson: red flags are where bots fail. **Adopted**: danger questions caught must stay 100% on the eval set (§5) |
| R13 | **WHO**, *Monitoring and evaluating digital health interventions* (2016) | stages: technical stability → usability and fidelity → effectiveness | This plan follows that order; effectiveness needs hospital outcomes and a comparison group, out of MVP scope |

### 7.4 Viet Nam

| # | Source | What it says | For Mother & Baby 360 |
|---|---|---|---|
| R14 | **QĐ 6858/QĐ-BYT** (2016, 83 hospital quality criteria, patient-centred; amended by QĐ 85 and QĐ 3936) and **QĐ 3652/QĐ-BYT** (03/12/2024: 2024–2025 assessment, satisfaction surveys of patients and health workers) | criteria such as A1.3 (improving the visit process and waiting); yearly satisfaction surveys of patients and staff | **Adopted**: `docs/build/pilot-survey.md`, a short anonymous survey for mothers and for nurses / doctors at the end of the pilot, in the Ministry's style (5-level scale, met-expectations %, would continue), scored by `tools/survey_score.py`. Following the exact Ministry form stays open (Q-M6) |
| R15 | **QĐ 5969/QĐ-BYT** (digital transformation: electronic records and cashless payment in every hospital) | national targets, no app-level indicator | Context only; the EMR link stays simulated (PRD) |
| R16 | Vietnamese pregnancy and hospital apps: **Mamibabi** (≈ 200,000 to "nearly half a million" users, self-reported), **Matida** (17,000 mothers in 4 months, self-reported), MoH + Ajinomoto nutrition software (20,000+ registrations since 12/2020), **MyVinmec**, **Medpro** (booking at 70+ hospitals; "200+" or "300+" facilities on different pages) | publish users, registrations or partner hospitals; booking apps claim shorter waiting, without published figures | No public response-time or outcome measure was found for any Vietnamese hospital app. Users / registrations is the one figure published; it belongs to the TCI app |

Where the evidence is thin: Vietnamese apps publish only user counts; most outcome figures abroad come from one programme (R1) or from vendors (R2, R4). No target in §3 is copied from a reference; they stay *proposed* until the team and the Client agree.

**Sources**

- Pregnancy remote monitoring: [Penn Medicine 2023 release](https://pennmedicine.org/news/news-releases/2023/may/remote-blood-pressure-monitoring-may-prevent-postpartum-health-issues) · [IHI summary](https://ihi.org/fr/node/24671) · [Penn CHTI — Heart Safe Motherhood](https://chti.upenn.edu/heart-safe-motherhood) · [WellSpan / Babyscripts press release](https://Www.prweb.com/releases/new-research-shows-remote-monitoring-is-effective-to-improve-postpartum-assessment-in-patients-with-hypertensive-disorders-of-pregnancy-302128308.html) · [Withings case summary](https://www.withings.com/us/en/health-solutions/insight-hub/remote-bp-monitoring-for-pregnancy-postpartum) · [NCT05124327](https://clinicaltrials.gov/study/NCT05124327) · [Postpartum remote BP qualitative study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13344225/) · [Health Recovery Solutions](https://www.healthrecoverysolutions.com/blog/maternal-health-remote-patient-monitoring) · [arXiv 2603.09052](https://arxiv.org/pdf/2603.09052)
- Patient apps: [NHS England, Dec 2025](https://www.england.nhs.uk/2025/12/record-numbers-using-nhs-app-to-manage-health/) · [NHS App statistics](https://digital.nhs.uk/data-and-information/publications/statistical/nhs-app-statistics) · [Mum and Baby app case study](https://www.england.nhs.uk/atlas_case_study/implementing-the-mum-and-baby-app-across-north-west-london/) · [MyCare review, JMIR mHealth 2022](https://mhealth.jmir.org/2022/11/e32757) · [Baby Buddy, Frontiers 2023](https://www.frontiersin.org/articles/10.3389/fdgth.2023.1155708/full) · [Portal engagement, AJMC 2026](https://www.ajmc.com/view/insights-into-patient-portal-engagement-leveraging-observational-electronic-health-data) · [Message response times, JAMA Netw Open](https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2839740) · [Alchemer benchmarks](https://alchemer.com/?p=20400) · [UXCam retention benchmarks](https://uxcam.com/blog/mobile-app-retention-benchmarks.md)
- Chatbots: [CHAI T&E framework](https://rai-content.chai.org/en/latest/general-health-advice-chatbot/t%26e-framework.html) · [Think FAST, npj Digit Med 2024](https://www.nature.com/articles/s41746-024-01074-z.pdf) · [Ada ED study, JMIR mHealth 2022](https://mhealth.jmir.org/2022/9/e38364) · [Ada vs Symptoma, JMIR 2024](https://jmir.org/2024/1/e56514/PDF) · [Which?](https://www.which.co.uk/news/article/can-you-trust-ai-symptom-checkers-aMR914u6vBdh) · [WHO guide](https://www.who.int/publications/i/item/9789241511766)
- Viet Nam: [QĐ 6858/QĐ-BYT](https://luatvietnam.vn/y-te/quyet-dinh-6858-qd-byt-bo-y-te-110596-d1.html) · [QĐ 3652/QĐ-BYT](https://kcb.vn/upload/2005611/20241206/3652-qdbyt_signed_61852.pdf) · [QĐ 5969/QĐ-BYT](https://luatvietnam.vn/khoa-hoc/quyet-dinh-5969-qd-byt-221000-d1.html) · [Báo Đầu tư — nutrition software](https://baodautu.vn/cac-benh-vien-toan-quoc-trien-khai-phan-mem-dinh-duong-me-va-be-d162622.html) · [Mamibabi](https://mamibabi.com.vn/intro/appthaiky) · [Eva — Matida](https://eva.vn/cuoc-song-me-bau/matida-app-ung-dung-theo-doi-thai-ky-danh-cho-me-bau-viet-c292a567623.html) · [Medpro — Chợ Rẫy](https://medpro.vn/cho-ray) · [Nhân Dân — Phụ sản Hà Nội telemedicine centre](https://nhandan.vn/post-617265.html)
