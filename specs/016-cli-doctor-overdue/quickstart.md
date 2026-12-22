# Quickstart: D-163

```bash
uv run tools/start_feature.py --check
uv run data/seed/generate_seed.py --check
uv run tools/check_data_model.py
uv run python -m pytest -q
```

Walk (seed clock, NOW = 27/09/2026 10:00): B escalates a case of Lan (it goes to Nguyễn Văn A); 30 min later (Routine /
High) with no answer from him the head nurse sees it in her banner and on the case page "Give to another doctor"; she
gives it: Vũ Minh Hải (doctor on duty) holds it. If Hải also does not answer in 30 min, it goes back to her and then to
Nguyễn Văn A only as the backup doctor when Hải was the late one.
