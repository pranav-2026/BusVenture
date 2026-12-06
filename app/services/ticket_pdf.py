from io import BytesIO


def build_ticket_pdf(booking,verification_url):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    import qrcode
    out=BytesIO(); pdf=canvas.Canvas(out,pagesize=A4); w,h=A4
    pdf.setFillColorRGB(1,1,1); pdf.rect(0,h-95,w,95,fill=1,stroke=0)
    pdf.setStrokeColorRGB(0,0,0); pdf.setLineWidth(2); pdf.line(35,h-95,w-35,h-95)
    pdf.setFillColorRGB(0,0,0); pdf.setFont('Helvetica-Bold',24); pdf.drawString(42,h-58,'BUSVENTURE')
    pdf.setFont('Helvetica',10); pdf.drawString(42,h-77,'YOUR JOURNEY STARTS HERE | E-TICKET')
    pdf.setFillColorRGB(.12,.15,.2); pdf.setFont('Helvetica-Bold',16); pdf.drawString(42,h-135,'E-TICKET / BOOKING CONFIRMATION')
    lines=[('Booking reference',booking.reference),('Passenger',booking.user.name),('Route',f'{booking.trip.route.source} -> {booking.trip.route.destination}'),('Journey date',booking.trip.departure.strftime('%d %b %Y')),('Departure',booking.trip.departure.strftime('%I:%M %p')),('Arrival',booking.trip.arrival.strftime('%I:%M %p')),('Operator',booking.trip.bus.operator.name),('Bus',f'{booking.trip.bus.name} ({booking.trip.bus.number})'),('Seats',booking.seats),('Passenger names',booking.passenger_names or booking.user.name),('Return journey',f'{booking.return_trip.route.source} -> {booking.return_trip.route.destination} · {booking.return_trip.departure.strftime("%d %b %Y %I:%M %p")} · Seats {booking.return_seats}' if booking.return_trip else 'Not booked'),('Boarding',booking.trip.route.boarding_point),('Dropping',booking.trip.route.dropping_point),('Return boarding',booking.return_trip.route.boarding_point if booking.return_trip else '--'),('Return dropping',booking.return_trip.route.dropping_point if booking.return_trip else '--'),('Total fare',f'INR {booking.total:.2f}'),('Payment','PAID — DEMO TRANSACTION'),('Status',booking.status.upper())]
    y=h-175
    for label,value in lines:
        pdf.setFont('Helvetica-Bold',10); pdf.drawString(45,y,label); pdf.setFont('Helvetica',10); pdf.drawString(170,y,str(value)[:90]); y-=25
    qr=qrcode.make(verification_url); q=BytesIO(); qr.save(q,format='PNG'); q.seek(0)
    pdf.drawImage(ImageReader(q),w-155,80,width=105,height=105); pdf.setFont('Helvetica',8)
    pdf.drawString(45,100,'Scan to verify this ticket. Payment and refund statuses follow the booking record.')
    pdf.save(); return out.getvalue()
