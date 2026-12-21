# Quickstart: ALR status (US-2)

Same install as `specs/001-alr-core/quickstart.md`, then:

```bash
uv run tools/start_feature.py --use specs/003-alr-status
uv run python -m pytest
uv run python -m uvicorn mb360.server:app --app-dir app --port 8000
```

Use `python -m` (Windows Smart App Control blocks the `.exe` shims — readiness report W1).

## Validation scenarios

*Steps updated on 21/12/2026 for the current demo: Vietnamese screens, three demo mothers (D-145). Open a mother on http://127.0.0.1:8000/tci/accounts.*

| # | Steps | Expected |
|---|---|---|
| 1 | **Nguyễn Thị Lan** → **Báo cáo của tôi** | Her reports and her chatbot case, newest first |
| 2 | Status "Đã xử lý", then type "Chatbot" | Only resolved rows; only chatbot rows |
| 3 | Open the resolved 150/95 report | S-026: seen by nurse Trần Thị B → "Không cần chuyển bác sĩ" → "Đã xử lý"; the nurse's answer |
| 4 | Open her symptom report "Chưa xem" | Later steps pending; the emergency block on top |
| 5 | `/staff` → nurse **Phạm Thị Lan** takes the case and sends guidance → back to S-026 | "Đã xem" with the nurse's name; her answer is shown |
