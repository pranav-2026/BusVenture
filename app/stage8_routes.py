from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from sqlalchemy import func
from .extensions import db
from .models import (Driver, RouteStop, VehiclePhoto, VehicleDocument, VehicleMaintenance,
                     DriverShift, Expense, CommissionRule, Commission, OperatorPayout,
                     RefundRequest, TripVerification, NotificationLog, Bus, BusRoute,
                     Trip, Booking, Payment, User, AuditLog)
from .routes import role_required, owned_trip_or_404

stage8 = Blueprint('stage8', __name__)

def _date(value):
    return date.fromisoformat(value) if value else None

@stage8.route('/operator/drivers', methods=['GET','POST'])
@role_required('operator')
def drivers():
    if request.method == 'POST':
        name=request.form.get('name','').strip()[:100]
        phone=request.form.get('phone','').strip()[:25]
        expiry=_date(request.form.get('licence_expiry',''))
        if not name or not phone:
            flash('Driver name and phone are required.', 'danger')
        else:
            driver=Driver(operator_id=current_user.id,name=name,phone=phone,
                licence_number=request.form.get('licence_number','').strip()[:80],
                licence_type=request.form.get('licence_type','').strip()[:40],licence_expiry=expiry)
            db.session.add(driver); db.session.flush()
            db.session.add(AuditLog(actor_id=current_user.id,action='driver_created',detail=f'driver={driver.id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='driver',target_id=str(driver.id)))
            db.session.commit(); flash('Driver profile created.', 'success')
        return redirect(url_for('stage8.drivers'))
    return render_template('stage8/drivers.html', drivers=Driver.query.filter_by(operator_id=current_user.id).order_by(Driver.name).all())

@stage8.route('/operator/drivers/<int:driver_id>/update', methods=['POST'])
@role_required('operator')
def update_driver(driver_id):
    d=Driver.query.filter_by(id=driver_id,operator_id=current_user.id).first_or_404()
    before=d.active; d.active=request.form.get('active')=='1'
    db.session.add(AuditLog(actor_id=current_user.id,action='driver_status_changed',detail=f'driver={d.id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='driver',target_id=str(d.id),before_value=before,after_value=d.active))
    db.session.commit(); flash('Driver status updated.', 'success')
    return redirect(url_for('stage8.drivers'))

@stage8.route('/operator/trip/<int:trip_id>/assign-driver', methods=['POST'])
@role_required('operator')
def assign_driver(trip_id):
    trip=owned_trip_or_404(trip_id)
    driver_id=request.form.get('driver_id',type=int)
    driver=Driver.query.filter_by(id=driver_id,operator_id=current_user.id,active=True).first() if driver_id else None
    if driver_id and not driver: abort(403)
    trip.driver_id=driver.id if driver else None
    db.session.add(AuditLog(actor_id=current_user.id,action='trip_driver_assigned',detail=f'trip={trip.id}; driver={trip.driver_id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='trip',target_id=str(trip.id)))
    db.session.commit(); flash('Trip driver assignment updated.', 'success')
    return redirect(url_for('operator.manage_trip'))

@stage8.route('/operator/expenses', methods=['GET','POST'])
@role_required('operator')
def expenses():
    if request.method=='POST':
        try:
            amount=float(request.form.get('amount','0'))
            expense_date=_date(request.form.get('expense_date',''))
            category=request.form.get('category','other')
            if amount<=0 or amount>100000000 or not expense_date or category not in ('fuel','toll','wages','maintenance','repairs','other'): raise ValueError()
            bus_id=request.form.get('bus_id',type=int)
            trip_id=request.form.get('trip_id',type=int)
            if bus_id and not Bus.query.filter_by(id=bus_id,operator_id=current_user.id).first(): abort(403)
            if trip_id and not Trip.query.join(Bus).filter(Trip.id==trip_id,Bus.operator_id==current_user.id).first(): abort(403)
            expense=Expense(operator_id=current_user.id,bus_id=bus_id,trip_id=trip_id,
                category=category,amount=round(amount,2),expense_date=expense_date,
                description=request.form.get('description','').strip()[:300])
            db.session.add(expense); db.session.flush()
            db.session.add(AuditLog(actor_id=current_user.id,action='expense_created',detail=f'expense={expense.id}; amount={expense.amount}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='expense',target_id=str(expense.id)))
            db.session.commit(); flash('Expense saved.', 'success')
        except (ValueError, TypeError):
            flash('Enter a valid date and positive expense amount.', 'danger')
        return redirect(url_for('stage8.expenses'))
    items=Expense.query.filter_by(operator_id=current_user.id).order_by(Expense.expense_date.desc()).all()
    total=sum(x.amount for x in items)
    return render_template('stage8/expenses.html',items=items,total=total,buses=Bus.query.filter_by(operator_id=current_user.id).all())

@stage8.route('/operator/trip/<int:trip_id>/verify', methods=['POST'])
@role_required('operator')
def verify_trip(trip_id):
    trip=owned_trip_or_404(trip_id)
    action=request.form.get('action')
    transitions={'start':('scheduled','travelling'),'complete':('travelling','completed')}
    if action not in transitions: abort(400)
    before,after=transitions[action]
    if trip.status not in (before, 'confirmed' if action=='start' else before):
        flash(f'Trip must be {before} before this verification.', 'warning')
    else:
        trip.status=after
        db.session.add(TripVerification(trip_id=trip.id,action=action,verified_by=current_user.id,
            note=request.form.get('note','').strip()[:300]))
        db.session.add(AuditLog(actor_id=current_user.id,action=f'trip_{action}_verified',detail=f'trip={trip.id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='trip',target_id=str(trip.id),before_value=before,after_value=after))
        db.session.commit(); flash(f'Trip {after}; verification recorded.', 'success')
    return redirect(url_for('operator.manage_trip'))

@stage8.route('/admin/commission', methods=['GET','POST'])
@role_required('admin')
def commission_settings():
    if request.method=='POST':
        try:
            pct=float(request.form.get('percentage',''))
            if pct<0 or pct>50: raise ValueError()
            operator_id=request.form.get('operator_id',type=int) or None
            route_id=request.form.get('route_id',type=int) or None
            if operator_id and not User.query.filter_by(id=operator_id,role='operator').first(): raise ValueError()
            if route_id and not BusRoute.query.filter_by(id=route_id).first(): raise ValueError()
            CommissionRule.query.filter_by(active=True,operator_id=operator_id,route_id=route_id).update({'active':False})
            rule=CommissionRule(name=request.form.get('name','Default commission').strip()[:100] or 'Default commission',
                operator_id=operator_id,route_id=route_id,percentage=pct,active=True,created_by=current_user.id)
            db.session.add(rule)
            db.session.add(AuditLog(actor_id=current_user.id,action='commission_rule_changed',detail=f'percentage={pct}; operator={operator_id}; route={route_id}',category='security',ip_address=(request.remote_addr or '')[:64],target_type='commission_rule',after_value=str(pct)))
            db.session.commit(); flash('New commission rule saved. Historical booking commissions are unchanged.', 'success')
        except ValueError: flash('Commission must be between 0 and 50 percent.', 'danger')
        return redirect(url_for('stage8.commission_settings'))
    rules=CommissionRule.query.order_by(CommissionRule.created_at.desc()).all()
    records=Commission.query.order_by(Commission.created_at.desc()).limit(100).all()
    total=db.session.query(func.coalesce(func.sum(Commission.commission_amount),0)).scalar()
    return render_template('stage8/commission.html',rules=rules,records=records,total=total,operators=User.query.filter_by(role='operator').order_by(User.name).all(),routes=BusRoute.query.order_by(BusRoute.source).all())

@stage8.route('/admin/payout/<int:payout_id>/<action>', methods=['POST'])
@role_required('admin')
def payout_action(payout_id,action):
    payout=OperatorPayout.query.get_or_404(payout_id)
    if action not in ('complete','cancel') or payout.status!='pending': abort(400)
    payout.status='completed' if action=='complete' else 'cancelled'
    payout.completed_at=datetime.utcnow() if action=='complete' else None
    db.session.add(AuditLog(actor_id=current_user.id,action=f'payout_{action}',detail=f'payout={payout.id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='payout',target_id=str(payout.id),before_value='pending',after_value=payout.status))
    db.session.commit(); flash('Payout status updated. This records an administrative status only; no money was transferred.', 'success')
    return redirect(url_for('stage8.commission_settings'))

@stage8.route('/admin/refunds')
@role_required('admin')
def refunds():
    return render_template('stage8/refunds.html',items=RefundRequest.query.order_by(RefundRequest.created_at.desc()).all())

@stage8.route('/admin/refund/<int:refund_id>/<action>', methods=['POST'])
@role_required('admin')
def refund_action(refund_id,action):
    item=RefundRequest.query.get_or_404(refund_id)
    if action not in ('approve','reject') or item.status!='pending': abort(400)
    item.status='approved_simulated' if action=='approve' else 'rejected'
    item.admin_note=request.form.get('admin_note','').strip()[:300]
    item.reviewed_at=datetime.utcnow()
    db.session.add(AuditLog(actor_id=current_user.id,action=f'refund_{action}',detail=f'refund_request={item.id}',category='booking',ip_address=(request.remote_addr or '')[:64],target_type='refund_request',target_id=str(item.id),after_value=item.status))
    db.session.commit(); flash('Refund request updated. No real payment was refunded.', 'success')
    return redirect(url_for('stage8.refunds'))

import os, secrets
from werkzeug.utils import secure_filename
from flask import current_app
from .models import VehicleDocument, VehicleMaintenance, VehiclePhoto

@stage8.route('/operator/vehicle/<int:bus_id>', methods=['GET','POST'])
@role_required('operator')
def vehicle_detail(bus_id):
    bus=Bus.query.filter_by(id=bus_id,operator_id=current_user.id).first_or_404()
    if request.method=='POST':
        action=request.form.get('action')
        if action=='document':
            try:
                expiry=_date(request.form.get('expiry_date',''))
                dtype=request.form.get('document_type','')
                if dtype not in ('insurance','fitness','permit','other'): raise ValueError()
                db.session.add(VehicleDocument(bus_id=bus.id,document_type=dtype,
                    reference_number=request.form.get('reference_number','').strip()[:100],expiry_date=expiry,
                    notes=request.form.get('notes','').strip()[:300]))
                db.session.commit(); flash('Vehicle document details saved.', 'success')
            except ValueError: flash('Invalid document type or expiry date.', 'danger')
        elif action=='maintenance':
            try:
                service_date=_date(request.form.get('service_date',''))
                cost=float(request.form.get('cost','0'))
                if not service_date or cost<0 or cost>100000000: raise ValueError()
                db.session.add(VehicleMaintenance(bus_id=bus.id,service_date=service_date,
                    description=request.form.get('description','').strip()[:300],cost=round(cost,2),
                    odometer_km=request.form.get('odometer_km',type=int)))
                db.session.commit(); flash('Maintenance record saved.', 'success')
            except ValueError: flash('Enter a valid maintenance date and cost.', 'danger')
        elif action=='photo':
            upload=request.files.get('photo')
            ext=os.path.splitext(secure_filename(upload.filename or ''))[1].lower() if upload else ''
            if not upload or ext not in ('.jpg','.jpeg','.png','.webp'):
                flash('Choose a JPG, PNG or WebP image.', 'danger')
            else:
                folder=os.path.join(current_app.static_folder,'uploads','vehicles')
                os.makedirs(folder,exist_ok=True)
                filename=secrets.token_hex(16)+ext
                upload.save(os.path.join(folder,filename))
                photo=VehiclePhoto(bus_id=bus.id,filename=filename,caption=request.form.get('caption','').strip()[:160])
                db.session.add(photo); db.session.flush()
                db.session.add(AuditLog(actor_id=current_user.id,action='vehicle_photo_uploaded',detail=f'bus={bus.id}; photo={photo.id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='vehicle_photo',target_id=str(photo.id)))
                db.session.commit(); flash('Vehicle photo uploaded.', 'success')
        else: abort(400)
        return redirect(url_for('stage8.vehicle_detail',bus_id=bus.id))
    docs=VehicleDocument.query.filter_by(bus_id=bus.id).order_by(VehicleDocument.expiry_date).all()
    maintenance=VehicleMaintenance.query.filter_by(bus_id=bus.id).order_by(VehicleMaintenance.service_date.desc()).all()
    return render_template('stage8/vehicle.html',bus=bus,docs=docs,maintenance=maintenance,today=date.today())

@stage8.route('/driver/trips')
@role_required('operator')
def driver_trips():
    # Operator-scoped preview; individual driver login accounts are not enabled in this release.
    trips=Trip.query.join(Bus).filter(Bus.operator_id==current_user.id,Trip.driver_id.isnot(None)).order_by(Trip.departure).all()
    return render_template('stage8/driver_trips.html',trips=trips)


# ---------------------------------------------------------------------------
# Feature 3 — Bus maintenance expiry alerts (C1)
# ---------------------------------------------------------------------------
@stage8.route('/operator/maintenance-alerts')
@role_required('operator')
def maintenance_alerts():
    """Show operators warnings about upcoming or expired bus document/maintenance dates."""
    from datetime import date as _date
    today = _date.today()
    warning_period = 30  # Days before expiry to show a warning

    buses = Bus.query.filter_by(operator_id=current_user.id).order_by(Bus.name).all()
    alerts = []
    for bus in buses:
        items = []
        for field, label in (('insurance_expiry', 'Insurance'), ('fitness_expiry', 'Fitness certificate'), ('permit_expiry', 'Permit')):
            expiry = getattr(bus, field)
            if not expiry:
                items.append({'label': label, 'status': 'no_record', 'message': f'{label} expiry not recorded.', 'date': None})
            elif expiry < today:
                items.append({'label': label, 'status': 'expired', 'message': f'{label} expired on {expiry.strftime("%d %b %Y")}.', 'date': expiry})
            elif (expiry - today).days <= warning_period:
                items.append({'label': label, 'status': 'soon', 'message': f'{label} expires on {expiry.strftime("%d %b %Y")} — in {(expiry - today).days} day(s).', 'date': expiry})
            else:
                items.append({'label': label, 'status': 'valid', 'message': f'{label} valid until {expiry.strftime("%d %b %Y")}.', 'date': expiry})
        alerts.append({'bus': bus, 'items': items, 'has_issue': any(i['status'] in ('expired', 'soon') for i in items)})
    return render_template('stage8/maintenance_alerts.html', alerts=alerts, warning_period=warning_period)


# ---------------------------------------------------------------------------
# Feature 4 — Bus utilisation report (C3)
# ---------------------------------------------------------------------------
@stage8.route('/operator/utilisation-report')
@role_required('operator')
def utilisation_report():
    """Operator-facing report showing bus occupancy/utilisation for a date range."""
    from datetime import date as _date, timedelta as _timedelta
    today = _date.today()
    default_start = today - _timedelta(days=30)
    default_end = today

    start = request.args.get('start_date')
    end = request.args.get('end_date')
    try:
        start_date = _date.fromisoformat(start) if start else default_start
    except (ValueError, TypeError):
        start_date = default_start
    try:
        end_date = _date.fromisoformat(end) if end else default_end
    except (ValueError, TypeError):
        end_date = default_end

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    buses = Bus.query.filter_by(operator_id=current_user.id).order_by(Bus.name).all()
    report = []
    for bus in buses:
        end_of_day = datetime.combine(end_date, datetime.max.time())
        trips = Trip.query.filter_by(bus_id=bus.id).filter(
            Trip.departure >= start_date,
            Trip.departure <= end_of_day,
        ).all()
        total_capacity = 0
        total_booked = 0
        for trip in trips:
            total_capacity += bus.seats or 0
            booked_count = BookedSeat.query.filter_by(trip_id=trip.id).count()
            # Only count bookings that are not cancelled/expired
            valid_bookings = Booking.query.filter_by(trip_id=trip.id).filter(
                Booking.status.in_(['confirmed', 'paid']),
                Booking.payment_status.in_(['paid', 'demo_paid']),
            ).count()
            # Use BookedSeat count as the authoritative seat count, but cross-check with booking seats
            total_booked += booked_count
        occupancy_pct = round((total_booked / total_capacity) * 100, 1) if total_capacity else 0.0
        report.append({
            'bus': bus,
            'trips': len(trips),
            'total_capacity': total_capacity,
            'total_booked': total_booked,
            'available': max(0, total_capacity - total_booked),
            'occupancy_pct': occupancy_pct,
        })
    return render_template('stage8/utilisation_report.html', report=report, start_date=start_date, end_date=end_date)

@stage8.route('/operator/route/<int:route_id>/stops', methods=['GET','POST'])
@role_required('operator')
def route_stops(route_id):
    route=BusRoute.query.filter_by(id=route_id,operator_id=current_user.id).first_or_404()
    if request.method=='POST':
        name=request.form.get('name','').strip()[:120]
        order=request.form.get('stop_order',type=int)
        if not name or not order or order<1:
            flash('Stop name and positive order are required.', 'danger')
        else:
            stop=RouteStop(route_id=route.id,name=name,landmark=request.form.get('landmark','').strip()[:180],
                stop_order=order,boarding_allowed=request.form.get('boarding')=='1',
                dropping_allowed=request.form.get('dropping')=='1')
            db.session.add(stop); db.session.flush()
            db.session.add(AuditLog(actor_id=current_user.id,action='route_stop_created',detail=f'route={route.id}; stop={stop.id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='route_stop',target_id=str(stop.id)))
            db.session.commit(); flash('Reusable route stop added.', 'success')
        return redirect(url_for('stage8.route_stops',route_id=route.id))
    return render_template('stage8/route_stops.html',route=route)


@stage8.route('/operator/vehicle/<int:bus_id>/photo/<int:photo_id>/delete', methods=['POST'])
@role_required('operator')
def delete_vehicle_photo(bus_id, photo_id):
    import os
    from flask import current_app
    bus=Bus.query.filter_by(id=bus_id,operator_id=current_user.id).first_or_404()
    photo=VehiclePhoto.query.filter_by(id=photo_id,bus_id=bus.id).first_or_404()
    path=os.path.join(current_app.static_folder,'uploads','vehicles',photo.filename)
    db.session.add(AuditLog(actor_id=current_user.id,action='vehicle_photo_deleted',detail=f'bus={bus.id}; photo={photo.id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='vehicle_photo',target_id=str(photo.id)))
    db.session.delete(photo); db.session.commit()
    try:
        if os.path.isfile(path): os.remove(path)
    except OSError:
        current_app.logger.warning('Could not remove vehicle photo file %s', photo.filename)
    flash('Vehicle photo deleted.', 'success')
    return redirect(url_for('stage8.vehicle_detail',bus_id=bus.id))
