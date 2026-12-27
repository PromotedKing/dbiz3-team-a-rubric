# ADR: hosting of the mother app (Session 11)

**Status:** proposed by Sang, 03/11/2026. The team confirms it at review.

## Decision

Host the app as one **Render Web Service, free plan**, from `render.yaml`, in the Singapore region.

## Why

The three selection questions of Session 11:

1. **Does the product have its own backend that must run continuously?** Yes: FastAPI renders every page and holds the session. So a web service, not serverless functions.
2. **Is it built with Streamlit or Gradio?** No.
3. **Does it need a database?** Yes, but SQLite built from the schema and the seed is enough for sample data, so the app needs no separate database service.

Rejected: Vercel and Netlify (no state kept between calls, so SQLite does not fit). Railway and Fly.io (Session 11 does not recommend them, as they now offer mainly trial plans). ngrok and Cloudflare Tunnel (the link stops when the laptop is off, and a tunnel does not pass the session).

## Trade-offs we accept

| Trade-off | Effect | Why it is acceptable now |
|---|---|---|
| The service sleeps after 15 idle minutes | The first visit waits about a minute; waking starts again from the sample data (QA BUG-28) | Kept awake by `.github/workflows/keep-awake.yml` since D-124 (below) |
| The disk is not kept | Each deploy or restart returns to the sample data; uploaded diary photos are lost | There is only invented data, and a clean start suits a demo; the app now says when the data was reset (D-124) |
| One sample mother for all visitors | Testers see each other's reports | Enough for Session 11 and 12; to review before the street tests of Session 13 |
| No password on the clinical web, the account list and the reset (D-205, proposed 26/12/2026; one shared password before, D-82) | Anybody with the link can act as a sample staff member, read what testers typed and empty the demo | The data is invented and the lecturers type nothing; `/metrics` and `/docs` keep the password; real staff sign-in stays open (spec-CLI §10 Q11) |
| Requests run one at a time | A slow chatbot call delays others | Traffic is a few testers, and one SQLite connection stays safe |

## Limits

No real patient data may be entered on the public link. The medical text is sample data, Pending SME (D-81), and the home screen says so.

## Update 17/12/2026: reports lost when the service sleeps (QA report BUG-28, D-124 proposed)

The QA report of 17/12/2026 found that the testers' reports vanish. Cause: the free plan has no persistent disk, so the
SQLite file is rebuilt from the sample data each time the service wakes from sleep, restarts or is deployed. The user
chose the free path:

- **Keep awake.** `.github/workflows/keep-awake.yml` calls the public `/readyz` every 10 minutes (GitHub may start a scheduled
  run some minutes late; Render sleeps after 15 idle minutes). No secret is used. Data now survives idle time, but **not** a
  deploy (every merge into `main`) or a restart by Render.
- **Say it.** When the server builds a fresh database, the TCI home and the demo panel show "Demo data was reset at {time}
  when the server started; reports sent before that are gone."

Limits to watch:

- Render gives a workspace **750 free instance hours a month**; one service kept awake uses about 720 – 744. A second free
  service in the same workspace would run out of hours, and Render then suspends the free services until the month ends. To
  save hours, narrow the cron to the testing hours (for example `*/10 0-15 * * *`, 07:00 – 22:59 Vietnam time).
- GitHub turns off scheduled workflows of a public repository after 60 days without activity; run it again from the Actions
  tab ("Run workflow") or push a commit.
- To stop it: disable the workflow in the Actions tab, or delete the file.

Real use (not chosen now; it costs money and the user upgrades the plan on Render themselves): the Starter plan
(7 USD a month, no sleep) with a persistent disk (0.25 USD per GB a month), mounted for example at `/var/data`, and
`MB360_DB=/var/data/mb360-app.sqlite` (the app already reads `MB360_DB`). Then deploys keep the data too, the reset line no
longer shows, and the sample data comes back only with the demo panel's reset button. Do not change `plan:` in
`render.yaml` before the plan is upgraded on Render, because a Blueprint sync may apply it.

## Update 22/12/2026: what the audit found (D-173 proposed)

- The keep-awake workflow really ran hours apart (GitHub delays scheduled runs) and 13 of 24 runs failed (the one inspected: HTTP 429). The
  running app now calls its own public `/livez` every 10 minutes (`app/mb360/keepalive.py`, address from `RENDER_EXTERNAL_URL`, set
  by Render). The workflow stays, to wake the app when it has stopped. The 750-hour limit above still applies.
- A schema change no longer empties a database file that is kept: its rows move to the new schema (`db.carry_over`). On the
  free plan the file itself is gone after a deploy, so this helps only on a team machine or with the paid disk.
- Still true: on the free plan **every merge into `main` brings back the sample data**. Only the paid plan with a disk changes that,
  and only the owner of the Render account can choose it.
