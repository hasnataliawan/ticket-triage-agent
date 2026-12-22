# Ticket Triage Agent

An AI agent for an IT service desk. For every incoming ticket it decides the **category**, the **priority (P1-P4)** and the **team** that should handle it, writes a one-line summary and a first reply for the user, and flags anything risky for a person to review. It is measured against 96 labelled tickets and compared with a keyword-rules baseline.

> **Result:** _Claude: X% of tickets fully right (category, priority and team) vs 32% for keyword rules; real P1s missed: Y of 15 vs 4 of 15._ Run `python -m triage.evaluate` to fill in X and Y.

![Queue screenshot](docs/queue-baseline.png)
_The queue with the keyword baseline. Note the VPN ticket sent to Identity & Access and the phishing ticket at P3: the kind of mistakes the AI should fix._

## Why

A service desk spends a lot of time reading tickets just to decide where they go. Wrong routing costs hours; a missed P1 (someone typed their password into a phishing page, a whole office offline) costs much more. Keyword rules are cheap but fail on anything worded differently. This agent reads the ticket like a person would and follows a written routing policy.

## How it works

```mermaid
flowchart LR
    T[New ticket] --> C[Claude + routing policy<br/>structured output]
    C --> V{Security or P1?}
    V -- yes --> R[Flag for human review<br/>enforced in code]
    V -- no --> Q[Queue sorted by priority]
    R --> Q
    Q --> D[Dashboard: summary, reason, draft reply]
```

- **One written policy** (`triage/models.py`, `POLICY`) defines categories, priorities and teams. The same text drives the AI and documents the rules for people.
- **Structured outputs:** the answer must match the `Triage` schema (enums for category, priority and team), so it never needs fixing up.
- **Safety in code, not only in the prompt:** security tickets and P1s always go to human review. Draft replies are never sent automatically.
- **Cheap to run:** low effort, the policy prompt is cached across tickets, and evaluation answers are cached in `results/` so re-running the report costs nothing.

## Evaluation

`data/tickets.jsonl` holds 96 invented but realistic tickets (12 per area, written by hand in `data/build_dataset.py`), including hard ones: two issues in one ticket, "VPN authentication failed" that is a network problem, a home router problem that isn't IT's job, an outage that is only P3.

| Triager | Category | Priority | Team | All three right | Real P1 marked P3/P4 | Security sent to review |
| --- | --- | --- | --- | --- | --- | --- |
| Keyword baseline | 62% | 48% | 62% | 32% | 4 of 15 | 9 of 14 |
| Claude | _run it_ | | | | | |

The full report with the most common mistakes is written to `results/report.md`.

## Run it

```bash
pip install -r requirements.txt

python -m triage.evaluate --baseline      # free, offline
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python -m triage.evaluate                 # baseline vs Claude, about 96 API calls the first time

DEMO=8 uvicorn triage.web:app --reload    # dashboard on http://localhost:8000
```

API: `POST /api/triage` with `{"subject": "...", "body": "..."}` returns the triage as JSON. The model defaults to `claude-opus-5-6` (`TRIAGE_MODEL` to change it).

## Tests

`pytest -q` checks the dataset labels, the request sent to Claude (with a fake client), the review rule, refusal handling, the scoring maths and the dashboard (including HTML escaping).

## What I'd add next

- Learn from corrections: when an agent re-routes a ticket, store it as an example for the prompt.
- Connect to a real helpdesk (Jira Service Management, ServiceNow or Freshdesk) through its API.
- Detect duplicates, so twenty "email is down" tickets become one incident.
