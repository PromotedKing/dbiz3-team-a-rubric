# Quickstart: D-164

```bash
uv run python -m pytest tests/unit/test_cli_canvas_ui.py tests/integration/test_cli_canvas_ui.py -q
uv run python -m uvicorn mb360.main:app --app-dir app --reload
```

By hand (demo, real clock): sign in as the nurse who holds an Urgent case, acknowledge it, keep the page open — a pop-up
every `take_within_min` (5 min) until the case moves to the head nurse at `act_within_min` (15 min); "Seen" closes it.
A High case gives a small box every 10 min. As the head nurse, Assign cases: "Assign to …", then "Undo" within 5 seconds.
