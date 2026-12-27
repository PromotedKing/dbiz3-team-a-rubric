"""D-213, D-214 (proposed): a case passed to a doctor tells the mother; "come in now" takes the place of older requests."""
import re

from mb360 import clock, persona
from mb360.acc import notices
from mb360.cli import actions
from tests.integration.helpers import vi
from tests.integration.test_server_restart import start  # noqa: F401 (fixture)
from tests.integration.test_urgent_nurse_first_2712 import report

M = f"/m/{persona.USER}"


def banner(client):
    page = client.get(f"{M}/timeline").text
    return int(re.search(r'data-newest="(\d+)"', page)[1]), re.search(r"<template data-news.*?</template>", page, re.S)[0]


def test_passing_the_case_to_a_doctor_is_news_for_the_mother(start):
    server, client = start()
    case = report(server, client)["case_id"]
    actions.acknowledge(server.conn, case, persona.NURSE, clock.now())
    seen, _ = banner(client)
    count = notices.unread_count(server.conn, persona.USER)
    actions.escalate(server.conn, case, persona.NURSE, clock.now())
    now, words = banner(client)
    assert notices.unread_count(server.conn, persona.USER) == count      # the count alone did not tell her
    assert now > seen and "bác sĩ" in words


def test_come_in_now_takes_the_place_of_the_older_request(start):
    server, client = start()
    before = notices.requested_visits(server.conn, persona.USER, clock.now())
    assert before and not any(v["now"] for v in before)                  # the demo: her doctor asked for an earlier visit
    case = report(server, client)["case_id"]
    actions.escalate(server.conn, case, persona.NURSE, clock.now())
    actions.send_guidance(server.conn, case, persona.DOCTOR, clock.now(), custom_text="Hẹn khám: Đến viện ngay")
    assert [v["now"] for v in notices.requested_visits(server.conn, persona.USER, clock.now())] == [True]
    home = client.get(f"{M}/home").text
    assert vi("Your doctor asks for an earlier visit") not in home and vi("Booked visit") in home


def test_back_to_notifications_goes_there(start):
    server, client = start()
    case = report(server, client)["case_id"]
    actions.send_guidance(server.conn, case, persona.NURSE, clock.now(), custom_text="Chị nằm nghỉ nhé.")
    answer = notices.new_answer(server.conn, persona.USER)["id"]
    client.post(f"{M}/notices/{answer}/understood")
    page = client.get(f"{M}/notices/{answer}").text
    link = re.search(r'<a href="([^"]+)" class="btn"([^>]*)>' + re.escape(vi("Back to notifications")), page)
    assert link[1] == f"{M}/notices" and "data-back" not in link[2]
