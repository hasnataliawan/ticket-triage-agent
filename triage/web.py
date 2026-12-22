"""A small service-desk queue: submit a ticket, see it triaged, sorted by priority.

uvicorn triage.web:app --reload   then open http://localhost:8000
Uses Claude when ANTHROPIC_API_KEY is set, otherwise the keyword baseline.
"""
from __future__ import annotations

import html
import itertools
import os

from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from . import baseline
from .models import Ticket, Triage

app = FastAPI(title="Ticket Triage Agent")
_ids = itertools.count(1)
QUEUE: list[tuple[Ticket, Triage]] = []


def _triager():
    if os.environ.get("ANTHROPIC_API_KEY"):
        from .agent import ClaudeTriager

        t = ClaudeTriager()
        return t.triage, f"Claude ({t.model})"
    return baseline.triage, "keyword baseline (set ANTHROPIC_API_KEY for Claude)"


TRIAGE, ENGINE = None, None


def triage_ticket(subject: str, body: str) -> tuple[Ticket, Triage]:
    global TRIAGE, ENGINE
    if TRIAGE is None:
        TRIAGE, ENGINE = _triager()
    ticket = Ticket(id=f"N{next(_ids):03d}", subject=subject.strip()[:200], body=body.strip()[:4000])
    from .agent import TriageError

    try:
        result = TRIAGE(ticket)
    except TriageError as exc:
        raise HTTPException(502, f"Triage failed: {exc}") from exc
    QUEUE.append((ticket, result))
    return ticket, result


@app.post("/api/triage")
def api_triage(ticket: dict) -> dict:
    if not ticket.get("subject") and not ticket.get("body"):
        raise HTTPException(400, "Send a subject and a body.")
    t, r = triage_ticket(ticket.get("subject", ""), ticket.get("body", ""))
    return {"id": t.id, **r.model_dump(mode="json")}


@app.post("/submit")
def submit(subject: str = Form(""), body: str = Form("")):
    if subject.strip() or body.strip():
        triage_ticket(subject, body)
    return RedirectResponse("/", status_code=303)


COLORS = {"P1": "#dc2626", "P2": "#ea580c", "P3": "#ca8a04", "P4": "#64748b"}


@app.get("/", response_class=HTMLResponse)
def index():
    e = html.escape
    rows = "".join(
        f"<tr><td><b style='color:{COLORS[r.priority.value]}'>{r.priority.value}</b></td>"
        f"<td>{e(t.subject)}<br><small>{e(r.summary)}</small></td><td>{r.category.value}</td>"
        f"<td>{e(r.team.value)}</td><td>{'⚑ review' if r.needs_human_review else ''}</td>"
        f"<td><small>{e(r.reason)}</small><details><summary>Draft reply</summary><p>{e(r.draft_reply)}</p></details></td></tr>"
        for t, r in sorted(QUEUE, key=lambda x: x[1].priority.value)
    )
    return f"""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Ticket Triage Agent</title><style>
body{{font-family:system-ui,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px;color:#0f172a}}
input,textarea{{width:100%;padding:8px;margin:4px 0;border:1px solid #cbd5e1;border-radius:8px;font:inherit}}
button{{background:#2563eb;color:#fff;border:0;border-radius:8px;padding:8px 16px;font:inherit}}
table{{width:100%;border-collapse:collapse;margin-top:16px}}td,th{{border-bottom:1px solid #e2e8f0;padding:8px;text-align:left;vertical-align:top}}
small{{color:#64748b}}</style></head><body>
<h1>Ticket Triage Agent</h1><p><small>Engine: {e(ENGINE or _triager()[1])}. Draft replies are never sent automatically.</small></p>
<form method=post action=/submit><input name=subject placeholder=Subject>
<textarea name=body rows=3 placeholder="Describe the problem"></textarea><button>Triage</button></form>
<table><tr><th>Priority</th><th>Ticket</th><th>Category</th><th>Team</th><th></th><th>Why</th></tr>{rows or '<tr><td colspan=6><small>No tickets yet.</small></td></tr>'}</table>
</body></html>"""


@app.on_event("startup")
def _demo():
    """DEMO=8 preloads eight sample tickets so the queue isn't empty in a demo."""
    n = int(os.environ.get("DEMO", "0"))
    if n:
        from .evaluate import load

        for r in load()[::max(1, 96 // n)][:n]:
            triage_ticket(r["subject"], r["body"])
