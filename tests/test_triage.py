from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from triage import baseline, evaluate, web
from triage.agent import ClaudeTriager, TriageError
from triage.models import Ticket, Triage


def make(**kw):
    base = dict(category="access", priority="P2", team="Identity & Access", summary="s", reason="r",
                draft_reply="Hi", needs_human_review=False)
    base.update(kw)
    return Triage(**base)


class FakeMessages:
    def __init__(self, resp):
        self.resp, self.kwargs = resp, None

    def parse(self, **kw):
        self.kwargs = kw
        return self.resp


def triager(resp):
    msgs = FakeMessages(resp)
    return ClaudeTriager(client=SimpleNamespace(beta=SimpleNamespace(messages=msgs))), msgs


T = Ticket(id="x", subject="Locked out", body="My account is locked")


def test_dataset_is_valid_and_labelled():
    rows = evaluate.load()
    assert len(rows) == 96
    for r in rows:
        Triage(**{**r, "summary": "", "reason": "", "draft_reply": "", "needs_human_review": False})


def test_claude_triager_sends_schema_and_policy():
    t, msgs = triager(SimpleNamespace(stop_reason="end_turn", parsed_output=make()))
    assert t.triage(T).team.value == "Identity & Access"
    assert msgs.kwargs["output_format"] is Triage
    assert "Security Operations" in msgs.kwargs["system"][0]["text"]
    assert msgs.kwargs["fallbacks"] == "default"


def test_security_and_p1_always_go_to_review():
    t, _ = triager(SimpleNamespace(stop_reason="end_turn", parsed_output=make(category="security", team="Security Operations")))
    assert t.triage(T).needs_human_review
    t, _ = triager(SimpleNamespace(stop_reason="end_turn", parsed_output=make(priority="P1")))
    assert t.triage(T).needs_human_review


def test_refusal_raises():
    t, _ = triager(SimpleNamespace(stop_reason="refusal", parsed_output=None))
    with pytest.raises(TriageError):
        t.triage(T)


def test_baseline_scores_are_stable():
    rows = evaluate.load()
    s = evaluate.score(rows, evaluate.run_baseline(rows))
    assert 0.5 < s["category"] < 0.8  # a reasonable baseline, not a straw man
    assert s["p1_total"] == 15


def test_score_counts_missed_p1():
    rows = [{"id": "a", "category": "outage", "priority": "P1", "team": "Network"}]
    preds = {"a": {"category": "outage", "priority": "P4", "team": "Network", "needs_human_review": False}}
    s = evaluate.score(rows, preds)
    assert s["p1_missed"] == 1 and s["all_three"] == 0


def test_web_queue(monkeypatch):
    monkeypatch.setattr(web, "TRIAGE", baseline.triage)
    monkeypatch.setattr(web, "ENGINE", "baseline")
    web.QUEUE.clear()
    c = TestClient(web.app)
    r = c.post("/api/triage", json={"subject": "Ransom note", "body": "files are .locked, pay bitcoin"})
    assert r.status_code == 200 and r.json()["priority"] == "P1"
    c.post("/submit", data={"subject": "<b>x</b>", "body": "printer jam"})
    page = c.get("/").text
    assert "Ransom note" in page and "&lt;b&gt;x&lt;/b&gt;" in page
