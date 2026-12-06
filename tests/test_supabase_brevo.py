import base64
from types import SimpleNamespace

import pytest

from app.services.supabase_auth import verify_email_otp
from app.services.ticket_email import ticket_email_html
from app.services.ticket_pdf import build_ticket_pdf


def test_otp_verification_requires_six_numeric_digits(monkeypatch):
    called=[]
    monkeypatch.setattr('app.services.supabase_auth.get_supabase_client',lambda: called.append(True))
    with pytest.raises(ValueError):
        verify_email_otp('passenger@example.test','12ab')
    assert called==[]


def test_otp_verification_returns_verified_supabase_user(monkeypatch):
    user=SimpleNamespace(id='auth-uuid',email='passenger@example.test')
    response=SimpleNamespace(user=user)
    client=SimpleNamespace(auth=SimpleNamespace(verify_otp=lambda args: response))
    monkeypatch.setattr('app.services.supabase_auth.get_supabase_client',lambda:client)
    assert verify_email_otp('passenger@example.test','123456').id=='auth-uuid'


def test_otp_verification_rejects_email_mismatch(monkeypatch):
    user=SimpleNamespace(id='auth-uuid',email='other@example.test')
    client=SimpleNamespace(auth=SimpleNamespace(verify_otp=lambda args:SimpleNamespace(user=user)))
    monkeypatch.setattr('app.services.supabase_auth.get_supabase_client',lambda:client)
    with pytest.raises(ValueError):
        verify_email_otp('passenger@example.test','123456')


def test_ticket_email_html_escapes_user_content():
    booking=SimpleNamespace(user=SimpleNamespace(name='<script>alert(1)</script>'),trip=SimpleNamespace(
        route=SimpleNamespace(source='<Salem>',destination='Chennai'),departure=__import__('datetime').datetime(2027,1,1,8,30),
        bus=SimpleNamespace(name='Express')),reference='BVTEST000001',seats='1A',total=500)
    html=ticket_email_html(booking)
    assert '<script>' not in html
    assert '&lt;script&gt;' in html
    assert '&lt;Salem&gt;' in html


def test_ticket_pdf_returns_pdf_bytes(app):
    from tests.test_core import make_trip
    from app.models import User,Booking,TicketVerification
    from app.extensions import db
    with app.app_context():
        trip=make_trip()
        user=User(name='PDF Passenger',email='pdf@example.test',role='passenger')
        user.set_password('StrongPass123!'); db.session.add(user); db.session.flush()
        booking=Booking(reference='BVPDF000001',user_id=user.id,trip_id=trip.id,seats='1A',total=500,status='confirmed',payment_status='paid')
        db.session.add(booking); db.session.flush()
        db.session.add(TicketVerification(booking_id=booking.id,token='verification-token'))
        db.session.commit()
        data=build_ticket_pdf(booking,'https://example.test/verify/verification-token')
        assert data.startswith(b'%PDF')
        assert len(data)>500
