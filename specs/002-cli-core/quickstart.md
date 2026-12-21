# Quickstart: CLI core (US-1, US-2)

Same install as `specs/001-alr-core/quickstart.md` (§1 – §3): `git clone …`, `uv sync`, then:

```bash
uv run tools/start_feature.py --use specs/002-cli-core
uv run python -m pytest
uv run python -m uvicorn mb360.server:app --app-dir app --port 8000
```

Use `python -m uvicorn` instead of the `uvicorn.exe` shim: Windows Smart App Control blocks the unsigned shim that uv creates (readiness report W1).

Open http://127.0.0.1:8000/staff (clinical web) — the mother side stays at http://127.0.0.1:8000/.

## Validation scenarios

*Steps updated on 21/12/2026 for the current demo: Vietnamese screens, three demo mothers (D-145). Open a mother on http://127.0.0.1:8000/tci/accounts.*

| # | Steps | Expected |
|---|---|---|
| 1 | `/staff` → nurse **Trần Thị B** | S-061 "Ca cần xử lý" with her name, sorted by priority |
| 2 | Filter "Chưa xem" | Only cases not viewed yet |
| 3 | Nurse **Phạm Thị Lan** → open a new above-threshold case of **Nguyễn Thị Mai** → **Nhận ca** | Status "Đã xem", the case carries her name (BR-014) |
| 4 | **Chuyển bác sĩ** | Status "Đã chuyển bác sĩ"; the nurse cannot close it |
| 5 | **Đổi** → doctor **Trần Thu Hà** (responsible for Mai) | The case is in her list and her notifications; a doctor who does not look after Mai gets 403 (BR-010) |
| 6 | Send guidance, then **Đóng ca** | The answer is saved and the status stays; closing gives "Đã xử lý" |
| 7 | Nurse → open a chatbot case of **Nguyễn Thị Lan** | The mother's question and the conversation |
| 8 | Mother side: report a new symptom, then refresh the nurse list | The new case is there, "Chưa xem" |
