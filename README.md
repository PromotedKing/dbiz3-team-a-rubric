# Mother & Baby 360° — Group A (DBIZ3)

Maternity remote-monitoring sub-app for Thu Cuc Hospital, embedded in the hospital's patient app (TCI app). The mother reviews visit data, reports doctor-flagged metrics or symptoms, keeps a pregnancy timeline and diary, and asks an AI chatbot; nurses and doctors triage and follow up her reports on a clinical web.

Agents: read [`AGENTS.md`](AGENTS.md) first.

## The product in short

- **Problem**: between two hospital visits an expectant mother cannot easily see what her results mean or whether a value or symptom needs attention, and turns to unverified sources or a busy hotline.
- **Users**: the expectant mother (primary); triage nurses and doctors (supporting).
- **Value**: her visit results in one place, a clear next step when a value is above the threshold, and one named nurse who gets her report at once.
- **MVP**: onboarding, health visibility, reports and alerts, pregnancy timeline and diary, AI chatbot, plus the clinical web that answers them. Out of scope: device sync, native booking, a risk score. Full scope and reasons: [`docs/prd.md`](docs/prd.md).

**Live app**: <https://mother-baby-360.onrender.com> (free plan: if it is asleep, the first page takes about a minute). Nothing asks for an account or a password: the mother's app, the account list and the clinical web are open (D-205, proposed). All data is invented; do not enter real patient data.

## Run the app

You need [Git](https://git-scm.com) and [uv](https://docs.astral.sh/uv/); uv installs Python 3.11 or later by itself.

```bash
git clone https://github.com/PromotedKing/dbiz3-team-a-rubric.git
cd dbiz3-team-a-rubric
uv sync
uv run python -m uvicorn mb360.server:app --app-dir app --port 8000
```

Open <http://localhost:8000>. No key, password or database set-up is needed on a laptop: the sample data is built at the first start, and without an API key the chatbot uses prepared answers. Clinical web: <http://localhost:8000/staff>. Accounts and the demo steps: [`HUONG-DAN-SU-DUNG.md`](HUONG-DAN-SU-DUNG.md).

```bash
uv run python -m pytest          # all tests, about 3 minutes
```

## What we hand in

| # | Item | Where |
|---|---|---|
| 1 | Source code | `app/mb360/`, `tests/`; commands above |
| 2 | Production link | <https://mother-baby-360.onrender.com>, hosted on Render (`docs/build/adr-hosting.md`) |
| 3 | User guide (Vietnamese) | [`HUONG-DAN-SU-DUNG.md`](HUONG-DAN-SU-DUNG.md) |
| 4 | Spec Kit artifacts | constitution `.specify/memory/constitution.md`; spec, plan and tasks in `specs/001-…` to `specs/018-…`; story → slice → tests: [test report §3](docs/build/test-report.md) |
| 5 | Spec Document and ERD | `specs/spec-*.md`, `data/data-model-MB360.md` |
| 6 | Test report | [`docs/build/test-report.md`](docs/build/test-report.md) |
| 7 | AI usage log | [`docs/ai-use-log.md`](docs/ai-use-log.md); prompts in `docs/build/agent-prompts.md`, every run in `docs/build/build-log.md` |
| 8 | Demo video and team sheet | [`mb360-demo.mp4`](docs/demo/mb360-demo.mp4) (3 min 30 s), [2-minute demo](docs/demo/mb360-demo-2phut.mp4), [58-second introduction](docs/demo/mb360-gioi-thieu-58s.mp4); [`docs/team-sheet.md`](docs/team-sheet.md) |

## The chain, in order of dependency (Session 7 rubric §3.1)

| # | Artefact | Where | Notes |
|---|---|---|---|
| 1 | PRD | `docs/prd.md` | MVP Scope v8 refined on 14/10/2026, with item IDs (M1 – M5, S1 – S2, C1, W1 – W4), the Must → module map (§7) and the scope changes with reasons (§8) |
| 2 | Spec Documents | `specs/spec-ACC.md`, `spec-HLT.md`, `spec-ALR.md`, `spec-CLI.md`, `spec-TML.md`, `spec-BOT.md`, `spec-APT.md` | Session 4 layout; Won't rows kept for traceability. `docs/spec/README.md` points here |
| 3 | Screen Specs and mockups | `screens/screen-spec-S-xxx.md`, `screens/img/S-xxx.png` | 34 specs. S-104 – S-107 (new IDs) show screenshots of the built app; S-030 has no image because the screen is removed (D-05); every built screen also has a screenshot of the current app (28/12/2026) in §2 of its spec, from `screens/img/app/`; the drawings are kept as history |
| 4 | Data model with Mermaid ERD | `data/data-model-MB360.md` | One model for the 7 modules (MODULE-ID MB360); §5 diagram check, §11 privacy declaration |
| 5 | Schema | `data/schema/schema-MB360.sql` | SQLite 3 |
| 6 | Seed files, generator, README | `data/seed/` | 30 CSV files named `NN_TABLE.csv`, loaded in filename order; `seed-report.md` holds the edge-case register |
| 7 | Agent contract | `AGENTS.md` | Hard rules, seed command, file owners (§7) |
| 8 | Spec Kit and Antigravity rule | `.specify/` (v1.0.1, constitution in `.specify/memory/constitution.md`), `.agents/rules/project-context.md`, `.agents/skills/`, `.claude/skills/` | Generated files: do not edit |
| 9 | Environment Readiness Report | `docs/env/readiness-report.md` | One row per member; T3 prompt and answer key |
| 10 | AI use log | `docs/ai-use-log.md` | One row per AI-drafted artefact |

Supporting documents: `docs/decisions.md` (decision log D-01 – D-225, open items, module scope), `docs/ui-label-reference.md` (UI conventions, English ↔ on-screen text), `docs/function-list.md`, `docs/screen-list.md`, `docs/architecture/`, `docs/data-model-freeze-worksheet.md` (7 structural questions for the team). Tools: `tools/check_env.py` (T1), `tools/check_data_model.py` (data model §5 and gate G3).

## Specification and data commands (from the repository root)

```bash
uv run tools/check_env.py --repo              # T1 (Path A: add --path A)
uv run data/seed/generate_seed.py             # seed command: checks the rules, loads schema + seed in memory, writes the CSV files (T2: git status stays clean)
uv run data/seed/generate_seed.py --check     # same checks, writes nothing
uv run tools/check_data_model.py              # diagram check (data model §5) and seed load in filename order
```

Python 3.11 or later; these scripts use the standard library only. Without uv: `python3 …` (Windows: `python …`).

## Markers used in the documents

`[NEEDS CLARIFICATION: …]` = information missing, with its owner in §10 of the spec; `[PENDING CLIENT: D-xx]` = designed, waiting for the Client; `DM-xx` = open question from the data model (§10 of the owning spec and §12.3 of the data model).
