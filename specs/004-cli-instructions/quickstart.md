# Quickstart: CLI instructions (US-3)

Same install as `specs/001-alr-core/quickstart.md`, then:

```bash
uv run tools/start_feature.py --use specs/004-cli-instructions
uv run python -m pytest
uv run python -m uvicorn mb360.server:app --app-dir app --port 8000
```

## Validation scenarios

*Steps updated on 21/12/2026 for the current demo: Vietnamese screens, three demo mothers (D-145). Open a mother on http://127.0.0.1:8000/tci/accounts.*

| # | Steps | Expected |
|---|---|---|
| 1 | `/staff` → doctor **Nguyễn Văn A** → a case of **Nguyễn Thị Lan** → add an instruction: Protein niệu, a note, your own guidance text → save | The instruction is listed with today's date and the doctor's name |
| 2 | Mother side → Lan → doctor's instructions | A Protein niệu card with the note and a link to report it |
| 3 | Report Protein niệu 2+ | S-028 shows the guidance text the doctor wrote |
| 4 | Nurse **Trần Thị B** opens the same case | Instructions listed, no form |
