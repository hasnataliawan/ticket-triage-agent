"""A keyword baseline: the kind of rules a help desk writes by hand.

It shows what the AI is compared against. It is deliberately reasonable, not a straw man.
"""
from __future__ import annotations

import re

from .models import Category, Priority, Team, Ticket, Triage

RULES: list[tuple[Category, list[str]]] = [
    (Category.security, ["phish", "fake", "suspicious", "stolen", "lost", "ransom", "virus", "threat", "gift card", "unknown device", "malware"]),
    (Category.outage, ["down", "nobody", "no one", "everyone", "whole office", "all printers", "outage"]),
    (Category.access, ["password", "locked", "mfa", "authenticator", "login", "log in", "sign in", "access denied", "sso", "permission"]),
    (Category.network, ["vpn", "wifi", "wi-fi", "internet", "dns", "network", "ethernet", "firewall"]),
    (Category.email, ["email", "outlook", "mailbox", "calendar", "bounce", "attachment"]),
    (Category.hardware, ["laptop", "screen", "monitor", "printer", "keyboard", "battery", "dock", "webcam", "phone", "mouse", "headset"]),
    (Category.software, ["excel", "error", "crash", "app", "erp", "license", "licence", "update", "teams", "bug"]),
    (Category.request, ["please install", "can i", "could i", "how do i", "need a", "please add", "please create", "request"]),
]

TEAM_FOR = {
    Category.access: Team.identity,
    Category.hardware: Team.workplace,
    Category.network: Team.network,
    Category.software: Team.applications,
    Category.email: Team.service_desk,
    Category.security: Team.security,
    Category.request: Team.service_desk,
    Category.outage: Team.applications,
}


def _has(text: str, word: str) -> bool:
    return re.search(rf"\b{re.escape(word)}", text) is not None


def triage(ticket: Ticket) -> Triage:
    text = f"{ticket.subject} {ticket.body}".lower()
    category = next((c for c, words in RULES if any(_has(text, w) for w in words)), Category.request)

    if category in (Category.outage,) or any(_has(text, w) for w in ["stolen", "ransom", "fake"]):
        priority = Priority.P1
    elif any(_has(text, w) for w in ["urgent", "today", "deadline", "can't", "cannot", "blocks", "blocked"]):
        priority = Priority.P2
    elif category == Category.request:
        priority = Priority.P4
    else:
        priority = Priority.P3

    return Triage(
        category=category,
        priority=priority,
        team=TEAM_FOR[category],
        summary=ticket.subject,
        reason="Keyword rules.",
        draft_reply="",
        needs_human_review=category == Category.security or priority == Priority.P1,
    )
