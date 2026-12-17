"""S-034 (D-119 proposed): a general answer shows the source it follows; the help guide says where answers come from."""
import pytest

from mb360.bot import knowledge
from tests.integration.helpers import vi


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setenv("MB360_LLM", "fake")


def test_general_answer_shows_its_source(client, user_id):
    uid = user_id("tci-000133")
    r = client.post(f"/m/{uid}/chat", data={"text": "Mẹ bầu có nên uống cà phê không?"})
    page = client.get(r.headers["location"]).text
    src = knowledge.by_id("caffeine")["source"]
    assert vi("Based on: {org} – {title}", org=src["org"], title=src["title"]) in page
    assert f'href="{src["url"]}"' in page and 'rel="noopener noreferrer"' in page


def test_answer_without_entry_shows_no_source(client, user_id):
    uid = user_id("tci-000133")
    r = client.post(f"/m/{uid}/chat", data={"text": "Bà bầu có nên đi xe máy không?"})
    assert "data-source" not in client.get(r.headers["location"]).text


def test_help_guide_says_where_answers_come_from(client, user_id):
    uid = user_id("tci-000133")
    r = client.post(f"/m/{uid}/chat", data={"text": "/help"})
    assert "data-knowledge" in client.get(r.headers["location"]).text
