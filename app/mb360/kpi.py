"""Product measures (D-113, proposed; docs/build/measurement-plan.md §3): is the app doing its job for mothers and staff?

Read from the data as it stands, nothing stored, no personal data out: every figure is a count, a share or a time.
"Above threshold" comes from THRESHOLD_RULE through cli.dashboard (thresholds.evaluate), never a number written here.
The 30-minute target is ALR SC-001 (a response from clinical staff within 30 minutes of an above-threshold report);
it is a service objective, not a clinical threshold."""
import json
import math
import sqlite3
from datetime import datetime, timedelta

from .alr import thresholds
from .cli import dashboard

DB_TIME = "%Y-%m-%d %H:%M"
from .cli.actions import RESPONSE_TARGET_MIN   # ALR SC-001 (30 minutes)
PERIODS = (7, 30, 0)               # days; 0 = everything in the database
INTENTS = ("general", "lookup", "needs_nurse", "out_of_scope", "small_talk", "hospital_info")   # bot.classify categories


def _minutes(start: str, end: str) -> int:
    return max(0, int((datetime.strptime(end, DB_TIME) - datetime.strptime(start, DB_TIME)).total_seconds() // 60))


def percentile(values: list[int], p: float) -> int | None:
    """Nearest-rank percentile (p50 = the typical case, p95 = 1 in 20 is slower)."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[min(rank, len(ordered)) - 1]


def share(part: int, whole: int) -> float | None:
    return round(part * 100 / whole, 1) if whole else None


def _since(now: datetime, days: int) -> str | None:
    return (now - timedelta(days=days)).strftime(DB_TIME) if days else None


def care(conn: sqlite3.Connection, now: datetime, days: int = 30, until: str | None = None) -> dict:
    """ALR SC-001, CLI SC-003: how fast and how fully the care team answers the mothers' cases. `until` (D-183, proposed): only
    the cases created before it, for the comparison with the period before."""
    since = _since(now, days)
    rows = [r for r in dashboard.cases(conn, now) if (since is None or r["created_at"] >= since) and (until is None or r["created_at"] < until)]
    first = dict(conn.execute("SELECT case_id, MIN(sent_at) FROM STAFF_RESPONSE GROUP BY case_id").fetchall())
    viewed = dict(conn.execute("SELECT case_id, MIN(changed_at) FROM CASE_STATUS_HISTORY WHERE status <> 'Not viewed' AND role <> 'System' "
                               "GROUP BY case_id").fetchall())
    now_text = now.strftime(DB_TIME)
    above = [r for r in rows if r["label"] == thresholds.ABOVE]
    answered_min = [_minutes(r["created_at"], first[r["case_id"]]) for r in above if r["case_id"] in first]
    overdue = [r for r in above if r["case_id"] not in first and _minutes(r["created_at"], now_text) > RESPONSE_TARGET_MIN]
    within = sum(1 for m in answered_min if m <= RESPONSE_TARGET_MIN)
    counted = len(answered_min) + len(overdue)         # still waiting but not yet late: not counted either way
    all_first = [_minutes(r["created_at"], first[r["case_id"]]) for r in rows if r["case_id"] in first]
    all_viewed = [_minutes(r["created_at"], viewed[r["case_id"]]) for r in rows if r["case_id"] in viewed]
    # CLI FR-032 (D-130; D-167 proposed): time until a nurse takes the case — her first acknowledgement or her first
    # status change, whichever came first (CARE_CASE.claimed_at is now the time of the assignment, not of the taking) —
    # and, per level, the share taken within RESPONSE_RULE.take_within_min
    claimed = dict(conn.execute("SELECT case_id, MIN(acknowledged_at) FROM CASE_ASSIGNMENT WHERE acknowledged_at IS NOT NULL "
                                "GROUP BY case_id").fetchall())
    taken_at = {r["case_id"]: min(t for t in (viewed.get(r["case_id"]), claimed.get(r["case_id"])) if t)
                for r in rows if viewed.get(r["case_id"]) or claimed.get(r["case_id"])}
    taken = {cid: _minutes(r["created_at"], taken_at[cid]) for r in rows if (cid := r["case_id"]) in taken_at}
    from .cli import duty, queue
    levels, rules = {r["case_id"]: r["level"] for r in queue.list_cases(conn)}, duty.rules(conn)
    by_level = {}
    for level in (queue.URGENT, queue.HIGH, queue.ROUTINE):
        limit = rules.get(level, {}).get("take_within_min")
        mine = [r for r in rows if levels.get(r["case_id"]) == level]
        late_open = [r for r in mine if r["case_id"] not in taken and r["status"] != "Resolved" and limit is not None
                     and _minutes(r["created_at"], now_text) > limit]
        ok = sum(1 for r in mine if r["case_id"] in taken and limit is not None and taken[r["case_id"]] <= limit)
        level_counted = sum(1 for r in mine if r["case_id"] in taken) + len(late_open)
        by_level[level] = {"limit": limit, "within": ok, "counted": level_counted, "pct": share(ok, level_counted),
                           "p50": percentile([taken[r["case_id"]] for r in mine if r["case_id"] in taken], 50)}
    return {
        "cases": len(rows),
        "by_source": {s: sum(1 for r in rows if r["case_source"] == s) for s in dashboard.SOURCES},
        "open": sum(1 for r in rows if r["status"] != "Resolved"),
        "resolved": sum(1 for r in rows if r["status"] == "Resolved"),
        "resolved_pct": share(sum(1 for r in rows if r["status"] == "Resolved"), len(rows)),
        "not_viewed": sum(1 for r in rows if r["status"] == "Not viewed"),
        "above": len(above),
        "above_within_target": within,
        "above_counted": counted,
        "above_within_target_pct": share(within, counted),
        "above_overdue_open": len(overdue),
        "above_first_response_p50": percentile(answered_min, 50),
        "above_first_response_p95": percentile(answered_min, 95),
        "first_response_p50": percentile(all_first, 50),
        "first_response_p95": percentile(all_first, 95),
        "first_view_p50": percentile(all_viewed, 50),
        "first_view_p95": percentile(all_viewed, 95),
        "taken_p50": percentile(list(taken.values()), 50),
        "taken_p95": percentile(list(taken.values()), 95),
        "taken_by_level": by_level,
        "escalated_pct": share(conn.execute(
            "SELECT COUNT(DISTINCT case_id) FROM CASE_STATUS_HISTORY WHERE status = 'Escalated to doctor' AND case_id IN (%s)"
            % ",".join("?" * len(rows)), [r["case_id"] for r in rows]).fetchone()[0] if rows else 0, len(rows)),
    }


def chatbot(conn: sqlite3.Connection, now: datetime, days: int = 30, until: str | None = None) -> dict:
    """BOT SC-001, SC-002: what mothers ask, how often the chatbot answers, hands over or declines, and how often the
    output check holds an answer back. AI_RESPONSE_LOG has no time column, so the last two count every stored answer."""
    since = _since(now, days)
    rows = conn.execute("SELECT parsed_intent, is_risk, handoff_choice FROM CHAT_MESSAGE WHERE sender = 'Mother' AND (? IS NULL OR sent_at >= ?) "
                        "AND (? IS NULL OR sent_at < ?)", (since, since, until, until)).fetchall()
    intents = {}
    for r in rows:
        intent = (json.loads(r["parsed_intent"]) or {}).get("intent") if r["parsed_intent"] else None
        if intent not in INTENTS:          # seed rows keep the older vocabulary ("nutrition", "personal_health" …)
            intent = "needs_nurse" if r["is_risk"] else "general"
        intents[intent] = intents.get(intent, 0) + 1
    offered = sum(1 for r in rows if r["is_risk"])
    connect = sum(1 for r in rows if r["handoff_choice"] == "Connect to nurse")
    logs = [json.loads(r[0]) if r[0] else {} for r in conn.execute("SELECT audit_log_entry FROM AI_RESPONSE_LOG")]
    held = sum(1 for e in logs if e.get("shown") in ("fallback", "reference"))
    local = sum(1 for e in logs if e.get("client") in ("local", "fake"))
    questions = len(rows)
    return {
        "questions": questions,
        "by_intent": dict(sorted(intents.items())),
        "answered_pct": share(intents.get("general", 0) + intents.get("lookup", 0) + intents.get("small_talk", 0)
                              + intents.get("hospital_info", 0), questions),
        "declined_pct": share(intents.get("out_of_scope", 0), questions),
        "handoff_offered": offered,
        "handoff_offered_pct": share(offered, questions),
        "handoff_connected": connect,
        "handoff_connected_pct": share(connect, offered),
        "ai_answers": len(logs),
        "held": held,
        "held_pct": share(held, len(logs)),
        "local_answers_pct": share(local, len(logs)),
    }


def mothers(conn: sqlite3.Connection, now: datetime, days: int = 30) -> dict:
    """ACC SC-001, HLT, TML SC-002: how far mothers get and what they use."""
    since = _since(now, days)
    accounts = conn.execute("SELECT COUNT(*) FROM USER_ACCOUNT").fetchone()[0]
    agreed = conn.execute("SELECT COUNT(DISTINCT user_id) FROM CONSENT_RECORD").fetchone()[0]
    profiled = conn.execute("SELECT COUNT(*) FROM PREGNANCY_PROFILE p JOIN CONSENT_RECORD c ON c.user_id = p.user_id").fetchone()[0]

    def active(sql: str) -> int:
        return conn.execute(sql, (since, since)).fetchone()[0]
    reporting = active("SELECT COUNT(DISTINCT user_id) FROM METRIC_REPORT WHERE ? IS NULL OR submitted_at >= ?")
    chatting = active("""SELECT COUNT(DISTINCT v.user_id) FROM CHAT_MESSAGE m JOIN CONVERSATION v ON v.conversation_id = m.conversation_id
                         WHERE m.sender = 'Mother' AND (? IS NULL OR m.sent_at >= ?)""")
    writing = active("SELECT COUNT(DISTINCT user_id) FROM DIARY_ENTRY WHERE ? IS NULL OR entry_date >= substr(?, 1, 10)")
    reports = active("SELECT COUNT(*) FROM METRIC_REPORT WHERE ? IS NULL OR submitted_at >= ?")
    # Adherence, as the remote blood-pressure programmes measure it (Penn Heart Safe Motherhood, WellSpan / Babyscripts):
    # of the mothers with an active doctor's instruction, how many reported that metric in the window.
    flagged = conn.execute("SELECT DISTINCT user_id, metric FROM WATCH_FLAG WHERE active = 1").fetchall()
    flagged_mothers = {f["user_id"] for f in flagged}
    adherent = {f["user_id"] for f in flagged if conn.execute(
        "SELECT 1 FROM METRIC_REPORT WHERE user_id = ? AND metric = ? AND (? IS NULL OR submitted_at >= ?) LIMIT 1",
        (f["user_id"], f["metric"], since, since)).fetchone()}
    # Share of metric reports above THRESHOLD_RULE (WellSpan / Babyscripts reported 9% critical readings)
    values = conn.execute("""SELECT r.metric, h.value, h.glucose_context FROM METRIC_REPORT r
                             JOIN HEALTH_METRIC_RECORD h ON h.record_id = r.health_metric_record_id
                             WHERE r.metric <> 'Symptom' AND (? IS NULL OR r.submitted_at >= ?)""", (since, since)).fetchall()
    above = sum(1 for v in values if thresholds.evaluate(conn, v["metric"], v["value"], v["glucose_context"]) == thresholds.ABOVE)
    return {
        "accounts": accounts, "agreed": agreed, "set_up": profiled,
        "set_up_pct": share(min(profiled, agreed), agreed),
        "reports": reports, "reporting": reporting, "chatting": chatting, "writing": writing,
        "flagged": len(flagged_mothers), "flagged_reporting": len(adherent), "flagged_reporting_pct": share(len(adherent), len(flagged_mothers)),
        "metric_reports": len(values), "metric_reports_above": above, "metric_reports_above_pct": share(above, len(values)),
    }


def measure(conn: sqlite3.Connection, now: datetime, days: int = 30) -> dict:
    return {"days": days, "care": care(conn, now, days), "chatbot": chatbot(conn, now, days), "mothers": mothers(conn, now, days),
            "target": RESPONSE_TARGET_MIN, "at": now}


def gauges(conn: sqlite3.Connection, now: datetime, days: int = 30) -> list[tuple[str, str, dict, float | None]]:
    """The same measures for /metrics (observe.Metrics.render), over the last `days` days. Low-cardinality labels only."""
    m = measure(conn, now, days)
    c, b, u = m["care"], m["chatbot"], m["mothers"]
    w = {"window": f"{days}d" if days else "all"}
    out = [("mb360_cases", "Cases opened in the window, by source.", {**w, "source": s}, n) for s, n in c["by_source"].items()]
    out += [
        ("mb360_cases_open", "Cases not resolved yet.", w, c["open"]),
        ("mb360_cases_not_viewed", "Cases no staff member has opened yet.", w, c["not_viewed"]),
        ("mb360_above_threshold_cases", "Cases from an above-threshold report (THRESHOLD_RULE).", w, c["above"]),
        ("mb360_above_threshold_response_within_target_ratio",
         f"Share of above-threshold cases answered within {RESPONSE_TARGET_MIN} min (ALR SC-001); late open cases count as missed.",
         w, None if c["above_within_target_pct"] is None else c["above_within_target_pct"] / 100),
        ("mb360_above_threshold_overdue_open", f"Above-threshold cases still without a response after {RESPONSE_TARGET_MIN} min.", w, c["above_overdue_open"]),
        ("mb360_first_response_minutes", "Minutes from case to first staff response.", {**w, "quantile": "0.5"}, c["first_response_p50"]),
        ("mb360_first_response_minutes", "Minutes from case to first staff response.", {**w, "quantile": "0.95"}, c["first_response_p95"]),
        ("mb360_chat_questions", "Questions mothers sent to the chatbot.", w, b["questions"]),
    ]
    out += [("mb360_chat_questions_by_intent", "Questions by how the chatbot routed them.", {**w, "intent": k}, n) for k, n in b["by_intent"].items()]
    out += [
        ("mb360_chat_handoff_offered", "Questions that got the nurse offer (BR-002).", w, b["handoff_offered"]),
        ("mb360_chat_handoff_connected", "Nurse offers the mother accepted.", w, b["handoff_connected"]),
        ("mb360_chat_answers_held_ratio", "Share of LLM answers held back by the output check (all stored answers).", {},
         None if b["held_pct"] is None else b["held_pct"] / 100),
        ("mb360_mothers_agreed", "Mothers who agreed to the terms.", {}, u["agreed"]),
        ("mb360_mothers_set_up", "Mothers who agreed and set up the pregnancy profile.", {}, u["set_up"]),
        ("mb360_mothers_reporting", "Mothers who sent a report in the window.", w, u["reporting"]),
        ("mb360_mothers_chatting", "Mothers who asked the chatbot in the window.", w, u["chatting"]),
        ("mb360_mothers_flagged", "Mothers with an active doctor's instruction.", {}, u["flagged"]),
        ("mb360_mothers_flagged_reporting", "Of those, mothers who reported an instructed metric in the window (adherence).", w, u["flagged_reporting"]),
        ("mb360_metric_reports_above_threshold_ratio", "Share of metric reports above THRESHOLD_RULE.", w,
         None if u["metric_reports_above_pct"] is None else u["metric_reports_above_pct"] / 100),
    ]
    return out
