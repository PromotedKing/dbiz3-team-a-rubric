# Data model: D-175

No change to tables, columns or seed. Written: WATCH_FLAG (a new row with `visit_id` = latest visit; the earlier row `active` = 0),
NOTIFICATION (type "Instruction reminder", `watch_flag_id` = one changed instruction). Read: VISIT, HEALTH_METRIC_RECORD,
THRESHOLD_RULE, PATIENT_ASSIGNMENT, STAFF, CARE_CASE, GUIDANCE_TEMPLATE. The technical table ACCESS_LOG gets the action "mother"
(a mother opened without a case).
