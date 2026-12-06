import base64,html,json
from datetime import datetime
from urllib.error import HTTPError,URLError
from urllib.request import Request,urlopen
from flask import current_app
from ..extensions import db
from ..models import TicketEmailDelivery
from .ticket_pdf import build_ticket_pdf


def ticket_email_html(booking):
    esc=lambda value: html.escape(str(value if value is not None else ''))
    route=f'{booking.trip.route.source} → {booking.trip.route.destination}'
    return f'''<!doctype html><html><body style="margin:0;background:#f4f6fa;font-family:Arial,sans-serif;color:#202938"><div style="max-width:620px;margin:24px auto;background:#fff;border-radius:12px;overflow:hidden"><header style="background:#17243a;color:#fff;padding:24px"><h1>BusVenture</h1><p>Your e-ticket is ready</p></header><main style="padding:24px"><p>Hello {esc(booking.user.name)},</p><p>Your booking is confirmed. Your PDF ticket is attached.</p><div style="border:1px solid #e4e8ef;border-radius:8px;padding:16px"><p><strong>Reference</strong><br>{esc(booking.reference)}</p><p><strong>Journey</strong><br>{esc(route)}</p><p><strong>Date</strong><br>{esc(booking.trip.departure.strftime('%d %b %Y'))}</p><p><strong>Departure</strong><br>{esc(booking.trip.departure.strftime('%I:%M %p'))}</p><p><strong>Bus / seats</strong><br>{esc(booking.trip.bus.name)} · {esc(booking.seats)}</p><p><strong>Total</strong><br>₹{float(booking.total):.2f}</p></div><p>Keep the attached PDF available during your journey.</p><p style="font-size:12px;color:#697386">Automated email. This project currently uses simulated payments.</p></main></div></body></html>'''


def _send(payload,key):
    req=Request('https://api.brevo.com/v3/smtp/email',data=json.dumps(payload).encode(),headers={'api-key':key,'accept':'application/json','content-type':'application/json'},method='POST')
    try:
        with urlopen(req,timeout=20) as response: return json.loads(response.read().decode() or '{}').get('messageId','')
    except HTTPError as exc: raise RuntimeError(f'Brevo rejected email (HTTP {exc.code}); check sender and API configuration.') from None
    except (URLError,TimeoutError,OSError): raise RuntimeError('Brevo is unreachable; retry the ticket email later.') from None


def send_booking_ticket_email(booking,verification_url):
    key=current_app.config.get('BREVO_API_KEY'); sender=current_app.config.get('BREVO_SENDER_EMAIL'); sender_name=current_app.config.get('BREVO_SENDER_NAME','BusVenture')
    delivery=TicketEmailDelivery.query.filter_by(booking_id=booking.id).first()
    if delivery and delivery.status=='sent': return True
    if delivery is None:
        delivery=TicketEmailDelivery(booking_id=booking.id,status='pending',attempts=0); db.session.add(delivery); db.session.flush()
    if not key or not sender:
        delivery.status='not_configured'; delivery.last_error='Set BREVO_API_KEY and BREVO_SENDER_EMAIL in hosting environment.'; db.session.commit(); return False
    try:
        pdf=build_ticket_pdf(booking,verification_url)
        payload={'sender':{'name':sender_name,'email':sender},'to':[{'email':booking.user.email,'name':booking.user.name}],'subject':f'Your BusVenture e-ticket · {booking.reference}','htmlContent':ticket_email_html(booking),'textContent':f'Your BusVenture ticket {booking.reference} is attached as a PDF.','attachment':[{'name':f'BusVenture-{booking.reference}.pdf','content':base64.b64encode(pdf).decode('ascii')}],'tags':['busventure-ticket']}
        delivery.attempts=(delivery.attempts or 0)+1; delivery.status='sending'; delivery.last_error=''; db.session.commit()
        message_id=_send(payload,key); delivery.status='sent'; delivery.message_id=message_id[:255]; delivery.sent_at=datetime.utcnow(); delivery.last_error=''; db.session.commit(); return True
    except Exception as exc:
        db.session.rollback(); delivery=TicketEmailDelivery.query.filter_by(booking_id=booking.id).first()
        if delivery: delivery.status='failed'; delivery.last_error=str(exc)[:500]; db.session.commit()
        current_app.logger.exception('Ticket email failed for %s',booking.reference); return False
