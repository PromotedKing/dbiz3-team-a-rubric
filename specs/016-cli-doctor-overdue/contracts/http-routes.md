# HTTP routes: D-142

| Method | Path | Who | Result |
|---|---|---|---|
| POST | `/staff/{id}/cases/{case_id}/give-doctor` | the head nurse, on a case that went to her by BR-028 | 303 to the case page `?done=give_doctor` ("Given to another doctor"); 403 not a head nurse or not hers; 409 no longer escalated or no longer waiting |

Every page that reads the case first writes the moves that fell due (BR-028), as BR-024.
