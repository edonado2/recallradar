"""Build and optionally email a recall digest for a saved profile."""

import argparse
import os
import smtplib
from email.message import EmailMessage

from .db import connect, get_profile
from .match import matching_recalls


def build_digest(profile_id: str = "demo") -> str:
    con = connect()
    profile = get_profile(con, profile_id)
    rows = [dict(row) for row in con.execute("SELECT * FROM recalls")]
    con.close()
    if profile is None:
        raise SystemExit(f"No profile named {profile_id!r}. Create one at /profile.")

    alerts = matching_recalls(rows, profile)
    lines = [f"RecallRadar digest — {profile['name']}", f"{len(alerts)} matching recall(s)", ""]
    for alert in alerts:
        lines.extend([
            f"- {alert['product_description']}",
            f"  Firm: {alert['recalling_firm']} | {alert['recall_initiation_date']}",
            f"  Why: {alert['why']}",
            f"  Recall: {alert['recall_number']}",
            "",
        ])
    lines.append("Source: openFDA food enforcement. Verify at https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts")
    return "\n".join(lines)


def send_digest(text: str, to: str) -> None:
    host = os.environ["SMTP_HOST"]
    message = EmailMessage()
    message["Subject"] = "Your RecallRadar digest"
    message["From"] = os.environ.get("SMTP_FROM", host)
    message["To"] = to
    message.set_content(text)
    with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587"))) as client:
        client.starttls()
        if os.environ.get("SMTP_USER"):
            client.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        client.send_message(message)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Print or email a recall digest")
    parser.add_argument("--profile", default="demo")
    args = parser.parse_args()
    digest = build_digest(args.profile)
    print(digest)
    con = connect()
    profile = get_profile(con, args.profile)
    con.close()
    if profile and profile["email"] and os.environ.get("SMTP_HOST"):
        send_digest(digest, profile["email"])
