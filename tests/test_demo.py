"""Offline checks that the demo tells the story it should. Run: python -m pytest -q  (or python tests/test_demo.py)"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from agent import data, pipeline
from agent.models import OfflineModel

CHANGE = data.load_change("CR-7")


def _run(settings):
    ctx = data.load(settings)
    res = pipeline.run(ctx, CHANGE, OfflineModel())
    return res, pipeline.score(res, CHANGE, ctx, total=len(data.load(data.Settings()).items) - 1)


def test_confirmed_context_finds_everything_without_false_alarms():
    res, sc = _run(data.Settings.profile("confirmed"))
    assert sc["found"] == 1.0 and not sc["false_alarms"]


def test_bare_backlog_shows_the_traps():
    res, sc = _run(data.Settings.profile("bare"))
    assert sc["found"] <= 0.6                      # misses, incl. all non-technical work (traps 2, 3)
    assert sc["false_alarms"]                       # keyword guesses (trap 1)
    assert any(a["type"] == "notify_customers" and a["status"].startswith("DONE") for a in res["actions"])  # trap 5


def test_scopes_block_customer_email():
    res, _ = _run(data.Settings.profile("confirmed"))
    email = [a for a in res["actions"] if a["type"] == "notify_customers"][0]
    assert email["status"].startswith("BLOCKED")


def test_unconfirmed_ai_link_is_read_only_when_allowed():
    s = data.Settings.profile("confirmed"); s.include_unconfirmed = True
    ctx = data.load(s)
    assert any(l["author"] == "ai" for l in ctx.links)
    assert not any(l["author"] == "ai" for l in data.load(data.Settings.profile("confirmed")).links)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
