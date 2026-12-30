"""A small service-desk queue: submit a ticket, see it triaged, sorted by priority.

uvicorn triage.web:app --reload   then open http://localhost:8000
Uses Claude when ANTHROPIC_API_KEY is set, otherwise the keyword baseline.
"""
from __future__ import annotations

import html
import itertools
import os
import re
from pathlib import Path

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


PAGE = (Path(__file__).parent / "static" / "page.html").read_text(encoding="utf-8")


def _row(t: Ticket, r: Triage) -> str:
    e = html.escape
    summary = f"<div><h3>In short</h3><p>{e(r.summary)}</p></div>" if r.summary != t.subject else ""
    review = "<span class='eye'>Needs a person to check</span>" if r.needs_human_review else ""
    return (f"<details class='t'><summary><h2>{e(t.subject)}</h2><div><b>{e(r.team.value)}</b>{e(r.category.value.capitalize())} {review}</div></summary>"
            f"<div class='more'>{summary}<div><h3>Why</h3><p>{e(r.reason)}</p></div>"
            f"<div><h3>Draft reply</h3><p>{e(r.draft_reply)}</p></div></div></details>")


@app.get("/", response_class=HTMLResponse)
def index():
    bands = "".join(
        f"<section class='band {p}'><p>{p}</p>" + "".join(_row(t, r) for t, r in QUEUE if r.priority.value == p) + "</section>"
        for p in ("P1", "P2", "P3", "P4") if any(r.priority.value == p for _, r in QUEUE))
    values = {"engine": html.escape(ENGINE or _triager()[1]),
              "bands": bands or "<section class='band P3'><p class='none'>No tickets yet.</p></section>"}
    return re.sub(r"\[\[(\w+)\]\]", lambda k: values[k[1]], PAGE)


@app.on_event("startup")
def _demo():
    """DEMO=8 preloads eight sample tickets so the queue isn't empty in a demo."""
    n = int(os.environ.get("DEMO", "0"))
    if n:
        from .evaluate import load

        for r in load()[::max(1, 96 // n)][:n]:
            triage_ticket(r["subject"], r["body"])
