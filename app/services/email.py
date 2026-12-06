import base64
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import current_app, render_template, url_for

from .tickets import build_ticket_pdf


def send_ticket_email(booking, verification):
    """Send an HTML booking confirmation with its PDF ticket through Brevo."""
    api_key = current_app.config.get("BREVO_API_KEY", "")
    sender_email = current_app.config.get("BREVO_SENDER_EMAIL", "")
    if not api_key or not sender_email:
        return "not_configured", "Brevo API key or verified sender is not configured."
    verification_url = url_for("main.verify_ticket", token=verification.token, _external=True)
    html = render_template("emails/ticket.html", booking=booking, verification_url=verification_url)
    pdf_bytes = build_ticket_pdf(booking, verification, verification_url)
    payload = {
        "sender": {"name": current_app.config.get("BREVO_SENDER_NAME", "BusVenture"), "email": sender_email},
        "to": [{"email": booking.user.email, "name": booking.user.name}],
        "subject": f"Your BusVenture ticket - {booking.reference}",
        "htmlContent": html,
        "attachment": [{
            "name": f"BusVenture-{booking.reference}.pdf",
            "content": base64.b64encode(pdf_bytes).decode("ascii"),
        }],
    }
    reply_to = current_app.config.get("BREVO_REPLY_TO", "")
    if reply_to:
        payload["replyTo"] = {"email": reply_to, "name": "BusVenture Support"}
    request = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={"accept": "application/json", "api-key": api_key, "content-type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=25) as response:
            if response.status not in (200, 201, 202):
                current_app.logger.warning("Brevo returned HTTP %s", response.status)
                return "failed", "Brevo did not accept the email."
        return "sent", ""
    except HTTPError as exc:
        current_app.logger.warning("Brevo email request failed with HTTP %s", exc.code)
        return "failed", f"Brevo rejected the email (HTTP {exc.code})."
    except (URLError, TimeoutError, OSError):
        current_app.logger.warning("Brevo email delivery request failed.")
        return "failed", "Could not reach Brevo. Please retry."
