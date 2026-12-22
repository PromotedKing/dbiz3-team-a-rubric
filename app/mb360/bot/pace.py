"""How many questions reach the LLM service (D-172, proposed; audit of 22/12/2026): the hosted app is public and the LLM
plan is free, so one visitor could use up everybody's quota. Technical limits, kept in memory since the start.
Only questions that need the LLM are counted. A danger sign, a health question, the nurse offer, a data lookup and the
fixed replies never wait here (spec-BOT §5.3 E-4, E-5)."""
import time
from collections import deque

PER_MOTHER, EVERYONE, MINUTE = 10, 25, 60.0
PER_DAY, DAY = 900, 24 * 3600.0


class Pace:
    def __init__(self, now=time.monotonic):
        self._now, self._asked = now, deque()       # (time, mother), oldest first, of the last day

    def allow(self, user_id: str) -> bool:
        """Counts the question when it may go to the LLM; False when a limit is reached (nothing counted)."""
        at = self._now()
        while self._asked and at - self._asked[0][0] >= DAY:
            self._asked.popleft()
        last = [who for t, who in self._asked if at - t < MINUTE]
        if len(self._asked) >= PER_DAY or len(last) >= EVERYONE or last.count(user_id) >= PER_MOTHER:
            return False
        self._asked.append((at, user_id))
        return True
