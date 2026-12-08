"""Email notifications. Sent on a background thread so the visitor isn't kept waiting.

Ways to send, first one configured wins:
- Brevo (BREVO_API_KEY + MAIL_FROM) or Resend (RESEND_API_KEY + MAIL_FROM): email services with an
  HTTPS API, so they work on Railway's Free/Hobby plans, where SMTP is blocked.
- Gmail API (GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN): sends from the company Gmail
  over HTTPS. Use this on hosts that block SMTP, such as Railway's Free/Hobby plans.
- SMTP (SMTP_HOST and friends).
Without either, messages are written to the log instead."""
import base64
import json
import logging
import os
import smtplib
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage
from email.utils import parseaddr

from flask import current_app, url_for

log = logging.getLogger(__name__)


_token = {"value": "", "expires": 0.0}
_token_lock = threading.Lock()


def _gmail_config():
    keys = ("GMAIL_CLIENT_ID", "GMAIL_CLIENT_SECRET", "GMAIL_REFRESH_TOKEN")
    values = {k: os.environ.get(k, "").strip() for k in keys}
    return values if all(values.values()) else None


def _gmail_access_token(gm):
    with _token_lock:
        if _token["value"] and time.time() < _token["expires"] - 60:
            return _token["value"]
        body = urllib.parse.urlencode({
            "client_id": gm["GMAIL_CLIENT_ID"], "client_secret": gm["GMAIL_CLIENT_SECRET"],
            "refresh_token": gm["GMAIL_REFRESH_TOKEN"], "grant_type": "refresh_token",
        }).encode()
        with urllib.request.urlopen("https://oauth2.googleapis.com/token", body, timeout=20) as res:
            data = json.load(res)
        _token.update(value=data["access_token"], expires=time.time() + int(data.get("expires_in", 3600)))
        return _token["value"]


def _deliver_gmail(gm, msg):
    try:
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        req = urllib.request.Request(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            data=json.dumps({"raw": raw}).encode(),
            headers={"Authorization": f"Bearer {_gmail_access_token(gm)}", "Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=20).close()
        log.warning("Email sent via Gmail: %r to %s", msg["Subject"], msg["To"])
    except urllib.error.HTTPError as err:
        log.error("Could not send email %r to %s via Gmail: %s %s", msg["Subject"], msg["To"],
                  err.code, err.read().decode(errors="replace")[:500])
    except Exception:
        log.exception("Could not send email %r to %s via Gmail", msg["Subject"], msg["To"])


def _post_json(url, payload, headers):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={
        "Content-Type": "application/json", "Accept": "application/json",
        "User-Agent": "kf4fortken-website/1.0", **headers})
    urllib.request.urlopen(req, timeout=20).close()


def _deliver_api(provider, key, sender, to, subject, body, reply_to):
    name, address = parseaddr(sender)
    name = name or "KF 4Fortken Holdings Ltd"
    try:
        if provider == "Brevo":
            payload = {"sender": {"name": name, "email": address}, "to": [{"email": to}],
                       "subject": subject, "textContent": body}
            if reply_to:
                payload["replyTo"] = {"email": reply_to}
            _post_json("https://api.brevo.com/v3/smtp/email", payload, {"api-key": key})
        else:
            payload = {"from": f"{name} <{address}>", "to": [to], "subject": subject, "text": body}
            if reply_to:
                payload["reply_to"] = reply_to
            _post_json("https://api.resend.com/emails", payload, {"Authorization": f"Bearer {key}"})
        log.warning("Email sent via %s: %r to %s", provider, subject, to)
    except urllib.error.HTTPError as err:
        log.error("Could not send email %r to %s via %s: %s %s", subject, to, provider,
                  err.code, err.read().decode(errors="replace")[:500])
    except Exception:
        log.exception("Could not send email %r to %s via %s", subject, to, provider)


def _deliver(cfg, msg):
    try:
        if cfg["SMTP_PORT"] == 465:
            server = smtplib.SMTP_SSL(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=20)
        else:
            server = smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=20)
            server.starttls()
        with server:
            if cfg["SMTP_USER"]:
                server.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
            server.send_message(msg)
    except Exception:
        log.exception("Could not send email %r to %s", msg["Subject"], msg["To"])


def send(to, subject, body, reply_to=None):
    cfg = current_app.config
    for provider, var in (("Brevo", "BREVO_API_KEY"), ("Resend", "RESEND_API_KEY")):
        key = os.environ.get(var, "").strip()
        if not key:
            continue
        sender = cfg["MAIL_FROM"]
        if "@" not in parseaddr(sender)[1]:
            log.error("Email not sent: set MAIL_FROM (e.g. KF 4Fortken <4fortken@gmail.com>) to use %s.", provider)
            return
        threading.Thread(target=_deliver_api, args=(provider, key, sender, to, subject, body, reply_to),
                         daemon=True).start()
        return
    gmail = _gmail_config()
    if not gmail and not cfg["SMTP_HOST"]:
        log.warning("Email not configured. Would have sent %r to %s", subject, to)
        return
    msg = EmailMessage()
    if cfg["MAIL_FROM"] or cfg["SMTP_USER"]:
        msg["From"] = cfg["MAIL_FROM"] or cfg["SMTP_USER"]
    msg["To"] = to
    msg["Subject"] = subject
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(body)
    if gmail:  # Gmail fills in the From address of the signed-in account when none is given
        threading.Thread(target=_deliver_gmail, args=(gmail, msg), daemon=True).start()
        return
    smtp = {k: cfg[k] for k in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD")}
    threading.Thread(target=_deliver, args=(smtp, msg), daemon=True).start()


def new_enquiry(enquiry, settings):
    """Alert the company, and confirm receipt to the visitor if they left an email."""
    link = url_for("admin.enquiry_detail", enquiry_id=enquiry["id"], _external=True)
    send(
        settings.get("notify_email") or settings.get("email"),
        f"New service request: {enquiry['service'] or 'General'} from {enquiry['name']}",
        f"Name: {enquiry['name']}\nPhone: {enquiry['phone']}\nEmail: {enquiry['email'] or '-'}\n"
        f"Service: {enquiry['service'] or '-'}\n\n{enquiry['message']}\n\nOpen in admin: {link}\n",
        reply_to=enquiry["email"] or None,
    )
    if enquiry["email"]:
        send(
            enquiry["email"],
            "We've received your request - KF 4Fortken Holdings Ltd",
            f"Hello {enquiry['name']},\n\nThank you for contacting KF 4Fortken Holdings Ltd. "
            f"We have received your request{' for ' + enquiry['service'] if enquiry['service'] else ''} "
            f"and will get back to you shortly.\n\nIf it's urgent, call us on {settings.get('phone1', '')}.\n\n"
            "KF 4Fortken Holdings Ltd\n",
        )
