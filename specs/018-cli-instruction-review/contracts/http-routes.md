# HTTP routes: D-175

| Method | Path | Who | Behaviour |
|---|---|---|---|
| GET | `/staff/{id}/mothers` | doctor (nurse: 403) | S-107: mothers in his care, a missed check-up first, then the newest visit (FR-048) |
| GET | `/staff/{id}/mothers/{user_id}` | doctor allowed by BR-030, else 403 | the review; nothing chosen in advance |
| POST | `/staff/{id}/mothers/{user_id}` | the same | `action_{flag}` = Continue / Edit / Stop, `note_`, `template_`, `text_`, `confirm_{flag}`; `add_metric`, `add_note`, `add_template`, `add_text`. 303 when saved or when nothing was chosen; 422 or 409 with the page and what was typed |
| POST | `/staff/{id}/cases/{case_id}/instructions` | doctor | unchanged form; now writes a new row (BR-030) |
