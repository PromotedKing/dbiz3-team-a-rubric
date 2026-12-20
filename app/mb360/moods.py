"""Shared daily mood values. A draft stays in the tab, never in the medical record."""
import json
from datetime import timedelta

CHOICES = (("low", "Worried"), ("tired", "Tired"), ("nervous", "Nervous"),
           ("okay", "Calm"), ("good", "Happy"))


def saved(conn, user_id, day):
    diary = conn.execute("""SELECT mood FROM DIARY_ENTRY WHERE user_id = ? AND entry_date = ?
                            AND mood IS NOT NULL ORDER BY rowid DESC LIMIT 1""", (user_id, day.isoformat())).fetchone()
    if diary and diary[0]:
        return diary[0]
    messages = conn.execute("""SELECT m.parsed_intent FROM CHAT_MESSAGE m JOIN CONVERSATION c USING(conversation_id)
                               WHERE c.user_id = ? AND m.sender = 'Mother' AND m.sent_at >= ? AND m.sent_at < ?
                               AND m.parsed_intent IS NOT NULL ORDER BY m.sent_at DESC, m.rowid DESC""",
                            (user_id, day.isoformat(), (day + timedelta(days=1)).isoformat()))
    for (parsed,) in messages:
        mood = dict(CHOICES).get(json.loads(parsed).get("check_in"))
        if mood:
            return mood
    return None
