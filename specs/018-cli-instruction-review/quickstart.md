# Quickstart: D-175

```bash
uv run python -m pytest tests/integration/test_instructions_per_visit.py -q
uv run python -m uvicorn mb360.server:app --app-dir app --port 8000
```

By hand: on the clinical web choose Dr. Trần Thu Hà, open "Mothers after a visit", then Nguyễn Thị Mai ("Instructions to
review"). Stop blood pressure without the confirmation: refused, nothing saved. With it: saved. For the mother's side, do the
same as Dr. Nguyễn Văn A for Nguyễn Thị Lan, then open her app from `/tci/accounts`: one notice, and the metric left S-027.
