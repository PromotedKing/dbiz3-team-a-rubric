"""Keeps the free hosted app awake (D-173, proposed; QA BUG-28, D-124). Render stops a free service after 15 minutes
without a visit, and waking it brings back the sample data. The scheduled GitHub workflow often starts hours late, so the
running app also calls its own public address. Only on the hosting platform; no setting, no secret, no data is sent."""
import logging
import threading
import time
import urllib.request

EVERY_S = 10 * 60
LOG = logging.getLogger("mb360.keepalive")


def ping(url: str) -> bool:
    """/livez answers without the database lock."""
    try:
        with urllib.request.urlopen(f"{url.rstrip('/')}/livez", timeout=30) as r:
            return r.status == 200
    except OSError as e:                  # URLError, HTTPError and timeouts
        LOG.warning("keep-awake call failed: %s", type(e).__name__)
        return False


def start(url: str | None) -> threading.Thread | None:
    if not url:
        return None

    def run():
        while True:
            time.sleep(EVERY_S)
            ping(url)
    thread = threading.Thread(target=run, name="keepalive", daemon=True)
    thread.start()
    return thread
