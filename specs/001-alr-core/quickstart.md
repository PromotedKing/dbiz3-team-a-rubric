# Quickstart: ALR core (US-1)

From a fresh clone, on Windows (PowerShell or Git Bash) or macOS (Terminal). The commands are the same on both; only the prerequisite install differs.

## 1. Prerequisites (once per laptop)

- Python 3.11 or later and uv (already checked by T1: `uv run tools/check_env.py --repo`).
- Git.

## 2. Install

```bash
git clone https://github.com/PromotedKing/dbiz3-team-a-rubric.git
cd dbiz3-team-a-rubric
uv sync                                              # creates .venv with the packages of pyproject.toml
uv run tools/start_feature.py --use specs/001-alr-core   # make this the active Spec Kit feature on this laptop
```

## 3. Check the seed (the data the app loads)

```bash
uv run data/seed/generate_seed.py --check   # expect: OK — 26 tables, 272 rows; ... nothing written
```

The app builds its SQLite database from `data/schema/schema-MB360.sql` and `data/seed/*.csv` at start-up; there is no separate load command and no database file in Git.

## 4. Run the tests

```bash
uv run python -m pytest
```

Expected once the slice is built: all tests pass; one test is `xfail` (valid ranges, ALR §10 Q9).

## 5. Start the app

```bash
uv run python -m uvicorn mb360.server:app --app-dir app --port 8000
```

Use `python -m uvicorn` instead of the `uvicorn.exe` shim: Windows Smart App Control blocks the unsigned shim that uv creates (readiness report W1).

Open http://127.0.0.1:8000, choose a mother, then follow the validation scenarios.

## 6. Validation scenarios (US-1)

*Steps updated on 21/12/2026 for the current demo: Vietnamese screens, three demo mothers (D-145). Open a mother on http://127.0.0.1:8000/tci/accounts.*

| # | Steps | Expected |
|---|---|---|
| 1 | **Nguyễn Thị Lan** → **Báo cáo chỉ số / triệu chứng** → Huyết áp 141/88, "Không có triệu chứng" → send | S-028 above-threshold page; a new case "Chưa xem" |
| 2 | Same mother → 120/80 with "Thai máy ít hơn bình thường" → send | S-026 with status "Chưa xem" (symptom case, BR-007) |
| 3 | Same mother → 128/82, "Không có triệu chứng" → send | Saved, back to S-027; no case |
| 4 | Same mother → Đường huyết without choosing the timing → send | Field error; nothing stored |
| 5 | Any mother → send with no symptom selected | Error under the symptom field (BR-017) |
| 6 | A mother without an instruction (**Nguyễn Thị An Nhiên**) → S-027 | Only the symptom report is offered |

The seed loads 163 rows in 28 tables (`data/seed/seed-report.md`).
