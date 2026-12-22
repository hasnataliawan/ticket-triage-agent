from __future__ import annotations

from enum import Enum

from pydantic import BaseModel


class Category(str, Enum):
    access = "access"
    hardware = "hardware"
    network = "network"
    software = "software"
    email = "email"
    security = "security"
    request = "request"
    outage = "outage"


class Priority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class Team(str, Enum):
    service_desk = "Service Desk"
    identity = "Identity & Access"
    workplace = "Workplace"
    network = "Network"
    applications = "Applications"
    security = "Security Operations"


class Ticket(BaseModel):
    id: str
    subject: str
    body: str


class Triage(BaseModel):
    """What the agent decides for one ticket."""

    category: Category
    priority: Priority
    team: Team
    summary: str  # one line for the queue
    reason: str  # why this priority and team, one sentence
    draft_reply: str  # first reply to the user; a person sends it, never the agent
    needs_human_review: bool


POLICY = """\
Categories:
- access: passwords, locked accounts, MFA, sign-in, permissions to folders or apps
- hardware: laptops, screens, printers, docks, phones, peripherals that are broken
- network: VPN, wifi, slow or missing connection, DNS, file server unreachable for one site or person
- software: an application misbehaves, errors, crashes, licences
- email: mailbox, Outlook, delivery, calendar sync
- security: phishing, leaked or typed-in passwords, lost or stolen devices, malware, data sent to the wrong person, someone seeing data they shouldn't
- request: something new is wanted (install, access, equipment, info, how-to); nothing is broken
- outage: a service is down or badly degraded for many people at once

Priority:
- P1: business stopped for many people, or an active security incident (credentials typed into a phishing page, lost or stolen device, ransomware, unknown sign-ins)
- P2: one person or one team blocked from working, a deadline today, or a security event that needs checking soon
- P3: degraded or annoying but a workaround exists
- P4: requests, questions, cosmetic issues

Teams:
- Service Desk: email and Outlook, general requests and how-to questions, software installs, anything unclear
- Identity & Access: accounts, passwords, MFA, SSO, permissions, joiners and leavers
- Workplace: physical devices, printers, desks, equipment, returns
- Network: VPN, wifi, internet, DNS, network sockets, firewall, phone lines
- Applications: business apps (ERP, CRM, timesheet, payroll, website, Teams, Office bugs), integrations
- Security Operations: everything in the security category

Always set needs_human_review true for P1 tickets and for every security ticket.
"""
