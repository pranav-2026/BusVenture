from io import BytesIO

import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def build_ticket_pdf(booking, verification, verification_url):
    """Build the printable ticket for browser downloads and email attachments."""
    out = BytesIO()
    pdf = canvas.Canvas(out, pagesize=A4)
    width, height = A4
    pdf.setFillColorRGB(1, 1, 1)
    pdf.rect(0, height - 95, width, 95, fill=1, stroke=0)
    pdf.setStrokeColorRGB(0, 0, 0)
    pdf.setLineWidth(2)
    pdf.line(35, height - 95, width - 35, height - 95)
    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawString(42, height - 58, "BUSVENTURE")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(42, height - 77, "YOUR JOURNEY STARTS HERE  |  E-TICKET")
    pdf.setFillColorRGB(.12, .15, .2)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(42, height - 135, "E-TICKET / BOOKING CONFIRMATION")
    trip = booking.trip
    lines = [
        ("Booking reference", booking.reference), ("Passenger", booking.user.name),
        ("Route", f"{trip.route.source} -> {trip.route.destination}"),
        ("Journey date", trip.departure.strftime("%d %b %Y")),
        ("Departure", trip.departure.strftime("%I:%M %p")),
        ("Arrival", trip.arrival.strftime("%I:%M %p")),
        ("Operator", trip.bus.operator.name), ("Bus", f"{trip.bus.name} ({trip.bus.number})"),
        ("Seats", booking.seats), ("Passenger names", booking.passenger_names or booking.user.name),
        ("Return journey", (f"{booking.return_trip.route.source} -> {booking.return_trip.route.destination} | {booking.return_trip.departure.strftime('%d %b %Y %I:%M %p')} | Seats {booking.return_seats}" if booking.return_trip else "Not booked")),
        ("Boarding", trip.route.boarding_point), ("Dropping", trip.route.dropping_point),
        ("Return boarding", booking.return_trip.route.boarding_point if booking.return_trip else "-"),
        ("Return dropping", booking.return_trip.route.dropping_point if booking.return_trip else "-"),
        ("Total fare", f"INR {booking.total:.2f}"), ("Payment", "PAID"),
        ("Status", booking.status.upper()),
    ]
    y = height - 175
    for label, value in lines:
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(45, y, label)
        pdf.setFont("Helvetica", 9)
        pdf.drawString(170, y, str(value).replace("\n", " ")[:90])
        y -= 22
    qr = qrcode.make(verification_url)
    qr_buffer = BytesIO()
    qr.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    pdf.drawImage(ImageReader(qr_buffer), width - 155, 70, width=105, height=105)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(45, 90, "Scan to verify this ticket against the BusVenture booking record.")
    pdf.save()
    return out.getvalue()
