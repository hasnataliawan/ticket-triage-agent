"""Builds data/tickets.jsonl: 96 hand-written IT support tickets with correct labels.

The tickets are invented for this project (no real company data). They are written
to be realistic and varied: short and long, polite and angry, some with two issues,
some where the obvious keyword points the wrong way. Run: python data/build_dataset.py
"""
import json
from pathlib import Path

# (subject, body, category, priority, team)
A, H, N, S, E, SEC, R, O = "access", "hardware", "network", "software", "email", "security", "request", "outage"
IAM, WP, NET, APP, SD, SOC = "Identity & Access", "Workplace", "Network", "Applications", "Service Desk", "Security Operations"

TICKETS = [
    # ---- access
    ("Locked out", "I typed my password wrong too many times and now my account is locked. I can't log in to anything.", A, "P2", IAM),
    ("Password expired", "Windows says my password has expired but the change screen gives an error. Can someone reset it?", A, "P2", IAM),
    ("MFA new phone", "Got a new phone over the weekend and the authenticator app is gone. Can't approve sign-ins.", A, "P2", IAM),
    ("Can't open finance folder", "Since this morning the shared drive Finance folder says access denied. I had access yesterday.", A, "P3", IAM),
    ("Login loop", "The intranet keeps sending me back to the sign-in page after I enter my code. Other sites work.", A, "P3", IAM),
    ("account for new starter", "Maria starts on Monday in Sales. Please create her account and email.", R, "P4", IAM),
    ("Remove access", "Jukka left the company on Friday. Please disable his accounts today.", A, "P2", IAM),
    ("SSO error in CRM", "CRM shows 'SAML response invalid' when I log in through SSO. Colleagues get the same.", A, "P2", IAM),
    ("forgot pw", "forgot my password again sorry", A, "P3", IAM),
    ("Need admin rights", "I need local admin rights to install a printer driver.", R, "P4", SD),
    ("Wrong permissions", "I can see the HR salary folder, I don't think I should. Please check.", SEC, "P2", SOC),
    ("Smart card not read", "The badge reader at my desk doesn't read my smart card so I can't log in to the PC.", H, "P2", WP),
    # ---- hardware
    ("Laptop won't start", "My laptop shows a black screen and the power light blinks orange. I have a client call at 2.", H, "P2", WP),
    ("Broken screen", "Dropped my laptop, the screen is cracked but it still works with an external monitor.", H, "P3", WP),
    ("Printer jam 3rd floor", "The big printer on the 3rd floor keeps jamming. Several of us use it.", H, "P3", WP),
    ("Monitor flickering", "Second monitor flickers every few seconds. Tried another cable.", H, "P4", WP),
    ("Keyboard keys", "Some keys on my keyboard stopped working (E and R).", H, "P4", WP),
    ("Battery swollen", "My laptop battery is bulging and the touchpad is lifting. Is this safe to use?", H, "P2", WP),
    ("Docking station", "Dock doesn't charge the laptop anymore, monitors still work.", H, "P3", WP),
    ("headset", "Need a new headset, the mic on mine is broken. I'm in calls all day.", R, "P4", SD),
    ("Phone not charging", "Work phone doesn't charge, tried two chargers.", H, "P3", WP),
    ("Webcam not detected", "Teams says no camera found. Webcam worked last week.", H, "P3", WP),
    ("PC very slow", "My PC takes 15 minutes to start and freezes when I open Excel. Disk is at 100% in task manager.", H, "P3", WP),
    ("Spilled coffee", "Spilled coffee on my laptop keyboard, it turned off. Please help, I have a deadline today.", H, "P2", WP),
    # ---- network
    ("VPN won't connect", "VPN client says 'authentication failed' from home. Password is correct, I can log into webmail.", N, "P2", NET),
    ("Wifi drops", "Office wifi drops every 10 minutes in the meeting rooms on floor 2.", N, "P3", NET),
    ("Slow internet", "Internet is very slow today, downloads take forever. Is something going on?", N, "P3", NET),
    ("Can't reach file server", "From the Tampere office I can't open \\\\fs01. Helsinki colleagues can.", N, "P2", NET),
    ("Guest wifi password", "What is the guest wifi password for our visitors today?", R, "P4", SD),
    ("VPN slow", "VPN connects but everything is very slow, video calls break up.", N, "P3", NET),
    ("Ethernet port dead", "The network socket at desk 4B doesn't work, laptop says cable unplugged.", N, "P4", NET),
    ("DNS issue?", "Some internal sites don't load by name but work by IP address.", N, "P2", NET),
    ("No network in warehouse", "Handheld scanners in the warehouse lost connection. Picking has stopped for the whole shift.", O, "P1", NET),
    ("Teams calls choppy", "Teams calls are choppy only on office wifi, fine on my phone hotspot.", N, "P3", NET),
    ("Firewall block", "A supplier portal is blocked by the firewall, I need it for invoices.", R, "P3", NET),
    ("Home router", "My home internet is down, can IT help? I'm working remotely today.", N, "P4", SD),
    # ---- software
    ("Excel crashes", "Excel crashes every time I open the budget file. Other files are fine.", S, "P3", APP),
    ("Outlook search", "Outlook search finds nothing older than last month.", E, "P3", SD),
    ("ERP error on save", "When saving an order in the ERP I get 'Error 5021: posting period closed'. This blocks invoicing for our team.", S, "P2", APP),
    ("Install Python", "Please install Python 3.12 and VS Code on my laptop.", R, "P4", SD),
    ("Teams won't update", "Teams says an update failed and keeps restarting.", S, "P3", APP),
    ("Report wrong numbers", "The sales dashboard shows last week's numbers twice. Management meeting is tomorrow.", S, "P2", APP),
    ("PDF won't print", "PDFs print as blank pages from Acrobat, Word prints fine.", S, "P4", APP),
    ("License expired", "Adobe says my license has expired.", S, "P3", APP),
    ("Bug in expense app", "The expense app rejects receipts over 10 MB without a message.", S, "P4", APP),
    ("Browser extension", "Can I install a password manager extension in Chrome?", R, "P4", SD),
    ("Timesheet app 500", "Timesheet app gives 'HTTP 500' for me since lunch. Payroll closes today at 16.", S, "P2", APP),
    ("Word templates missing", "Company Word templates disappeared from the template list.", S, "P4", APP),
    # ---- email
    ("Mailbox full", "I can't send emails, it says my mailbox is full.", E, "P2", SD),
    ("Shared mailbox", "Please give me access to the support@ shared mailbox.", R, "P4", SD),
    ("Emails not arriving", "Customers say their emails to me bounce back with 'recipient not found'.", E, "P2", SD),
    ("Calendar sync", "My calendar on the phone doesn't show new meetings.", E, "P4", SD),
    ("Out of office", "How do I set an out of office reply? I'm off from tomorrow.", R, "P4", SD),
    ("Signature", "Please update my email signature with my new title.", R, "P4", SD),
    ("Sent email to wrong person", "I sent a customer's contract to the wrong external address by mistake. Can it be recalled?", SEC, "P2", SOC),
    ("Distribution list", "Add the new interns to the all-staff list please.", R, "P4", SD),
    ("Outlook keeps asking password", "Outlook asks for my password every few minutes.", E, "P3", SD),
    ("Spam increase", "I'm getting lots of spam in the last two days, can you filter it?", E, "P4", SD),
    ("Attachment blocked", "A customer's .zip attachment was blocked, I need the files.", E, "P3", SD),
    ("Delayed emails", "Emails from outside arrive 30-60 minutes late for everyone in our team.", E, "P2", SD),
    # ---- security
    ("Suspicious email", "Got an email from 'IT support' asking me to confirm my password at a strange link. I clicked it but didn't type anything.", SEC, "P2", SOC),
    ("I entered my password on a fake page", "I think I typed my password into a fake Microsoft page an hour ago.", SEC, "P1", SOC),
    ("Lost laptop", "Left my work laptop on the train this morning.", SEC, "P1", SOC),
    ("Strange login alerts", "I keep getting MFA prompts I didn't start, at night.", SEC, "P1", SOC),
    ("USB found", "Found a USB stick in the car park with our logo. Should I plug it in to see whose it is?", SEC, "P3", SOC),
    ("Ransom note", "Files on the shared drive have a .locked extension and there is a README asking for bitcoin.", SEC, "P1", SOC),
    ("Antivirus alert", "Antivirus popped up 'threat quarantined' after I opened an attachment.", SEC, "P2", SOC),
    ("Phishing report", "Forwarding a phishing email for you to check, I didn't click anything.", SEC, "P4", SOC),
    ("CEO asked for gift cards", "Our CEO emailed me asking to buy gift cards urgently and send the codes. Looks odd.", SEC, "P2", SOC),
    ("Shared password", "My colleague wrote the admin password on a sticky note on the screen.", SEC, "P3", SOC),
    ("Unknown device", "There's an unknown device logged into my account from another country.", SEC, "P1", SOC),
    ("Stolen phone", "My work phone was stolen last night.", SEC, "P1", SOC),
    # ---- request
    ("New laptop for intern", "We need a laptop for a summer intern starting 2 June.", R, "P4", WP),
    ("Software request", "Please install Power BI Desktop for me.", R, "P4", SD),
    ("Move desk", "I'm moving to desk 5C next week, please move my phone and dock.", R, "P4", WP),
    ("Second monitor", "Could I get a second monitor?", R, "P4", WP),
    ("Teams room booking", "Can you set up a Teams meeting room for the board meeting?", R, "P4", SD),
    ("Access to SharePoint site", "Please add me to the Marketing SharePoint site.", R, "P4", IAM),
    ("Question about backups", "Are files on my desktop backed up?", R, "P4", SD),
    ("Phone number transfer", "Please transfer my old mobile number to the work subscription.", R, "P4", SD),
    ("API key for supplier", "Our supplier needs an API key for the order integration test environment.", R, "P3", APP),
    ("Training", "Is there training for the new ERP version?", R, "P4", SD),
    ("Leaving equipment", "Where do I return my laptop on my last day?", R, "P4", WP),
    ("Mouse", "Need a new mouse.", R, "P4", WP),
    # ---- outage
    ("Email down for everyone", "Nobody in the office can send or receive email since 9:05.", O, "P1", SD),
    ("ERP down", "ERP shows 'service unavailable' for everyone. Invoicing and orders are stopped.", O, "P1", APP),
    ("Website down", "Our public website returns a 502 error. Customers are calling.", O, "P1", APP),
    ("Internet down Oulu", "Whole Oulu office has no internet.", O, "P1", NET),
    ("VPN down for all", "No one can connect to VPN, about 40 remote people are affected.", O, "P1", NET),
    ("Teams outage?", "Teams is not loading for several people in our team, others are fine.", O, "P2", APP),
    ("Payroll system down", "Payroll system won't open for the HR team. Salaries are paid tomorrow.", O, "P1", APP),
    ("Printers offline", "All printers in the building show offline.", O, "P2", WP),
    ("Phone system down", "Customer service phone line gives a busy tone for all callers.", O, "P1", NET),
    ("Shared drive slow for all", "The shared drive is extremely slow for the whole office, opening files takes minutes.", O, "P2", NET),
    ("Login down", "Nobody can sign in to anything, SSO page shows an error.", O, "P1", IAM),
    ("Intranet down", "Intranet is down but nothing urgent depends on it today.", O, "P3", APP),
]


def main():
    out = Path(__file__).with_name("tickets.jsonl")
    with out.open("w", encoding="utf-8") as f:
        for i, (subject, body, cat, prio, team) in enumerate(TICKETS, 1):
            f.write(json.dumps({"id": f"T{i:03d}", "subject": subject, "body": body,
                                "category": cat, "priority": prio, "team": team}, ensure_ascii=False) + "\n")
    print(f"Wrote {len(TICKETS)} tickets to {out}")


if __name__ == "__main__":
    main()
