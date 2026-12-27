"""D-221 (proposed): "How to measure" opens over S-025A and S-051, in the language of the page, one drawing per text."""
import json
import re
from pathlib import Path

import pytest

from mb360 import measuring, ui
from tests.integration.helpers import vi

STATIC = Path(measuring.__file__).parent / "static"


def texts(page: str) -> dict:
    return json.loads(re.search(r'data-m="texts">(.*?)</script>', page, re.S)[1])


@pytest.mark.parametrize("metric, key", [("Blood pressure", "bp"), ("Blood glucose", "glu"), ("Urine protein", "uri")])
def test_the_report_form_opens_the_guide_of_its_metric(client, user_id, metric, key):
    page = client.get(f"/m/{user_id('tci-000123')}/report", params={"metric": metric}).text
    assert re.findall(r'data-measure="(\w+)"', page) == [key] and vi(measuring.TITLES[key]) in page
    before = page[:page.index('<dialog class="measure"')]
    assert before.rindex("</form>") > before.rindex("<form")      # outside the form: its buttons send nothing


def test_symptoms_have_no_guide(client, user_id):
    assert "data-measure" not in client.get(f"/m/{user_id('tci-000123')}/report", params={"metric": "Symptom"}).text


def test_the_diary_links_the_three_metrics_it_asks_for(client, user_id):
    page = client.get(f"/m/{user_id('tci-000123')}/diary/new").text
    assert re.findall(r'data-measure="(\w+)"', page) == ["wt", "tmp", "hr"]
    assert texts(page)["guides"][0]["steps"][0]["t"] == "Ngồi tựa lưng thoải mái"


def test_every_text_of_the_guide_has_its_vietnamese_label():
    def strings(x):
        return [x] if isinstance(x, str) else [s for y in x or [] for s in strings(y)]
    missing = {s for _, *rest in measuring.GUIDES for s in strings(rest) if s not in ui.LABELS}
    assert not missing


def test_the_drawing_has_a_point_for_every_label():
    js = (STATIC / "measure-3d.js").read_text(encoding="utf-8")
    drawn = js[js.index("const LB="):js.index("const els=")]
    for key, _, _, steps in measuring.GUIDES:
        block = re.search(rf"\b{key}:(\[.*?\]\])(?:,\n|\}};)", drawn, re.S)[1]
        rows = json.loads(re.sub(r"(?<=[\[,-])\.", "0.", block.replace("'", '"')))
        assert [[len(side) for side in step] + [0] * (2 - len(step)) for step in rows] == [[len(good), len(wrong)] for *_, good, wrong in steps], key
