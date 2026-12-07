from datetime import datetime, timedelta
from io import StringIO
import csv
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, make_response
from flask_login import current_user
from sqlalchemy import func, or_
from .extensions import db
from .models import (User, Bus, BusRoute, Trip, Booking, Payment, Commission,
                     OperatorPayout, Expense, RefundRequest, AuditLog, FraudAlert,
                     PlatformSetting, Coupon, Review)
from .routes import role_required

admin_pro = Blueprint('admin_pro', __name__)


def write_audit(action, category='general', detail='', target_type='', target_id='', before='', after=''):
    db.session.add(AuditLog(actor_id=current_user.id, action=action, detail=str(detail)[:500],
        category=category, ip_address=(request.remote_addr or '')[:64],
        target_type=target_type[:40], target_id=str(target_id)[:64],
        before_value=str(before)[:4000], after_value=str(after)[:4000]))


def _count_bookings(query):
    return query.count()

def _csv_row(writer, values):
    safe=[]
    for value in values:
        if value is None: value=''
        text=str(value)
        if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')): text="'"+text
        safe.append(text)
    writer.writerow(safe)


@admin_pro.route('/admin/operators')
@role_required('admin')
def operators():
    rows=User.query.filter_by(role='operator').order_by(User.created_at.desc()).all()
    return render_template('admin_pro/operators.html', rows=rows)


@admin_pro.route('/admin/operators/<int:operator_id>')
@role_required('admin')
def operator_detail(operator_id):
    from .models import Driver
    operator=User.query.filter_by(id=operator_id,role='operator').first_or_404()
    buses=Bus.query.filter_by(operator_id=operator.id).order_by(Bus.id.desc()).all()
    drivers=Driver.query.filter_by(operator_id=operator.id).order_by(Driver.name).all()
    trips=Trip.query.join(Bus).filter(Bus.operator_id==operator.id).order_by(Trip.departure.desc()).limit(100).all()
    trip_ids=[x.id for x in trips]
    bookings=Booking.query.filter(or_(Booking.trip_id.in_(trip_ids),Booking.return_trip_id.in_(trip_ids))).order_by(Booking.created_at.desc()).limit(100).all() if trip_ids else []
    trip_booking_counts={tid:Booking.query.filter(or_(Booking.trip_id==tid,Booking.return_trip_id==tid)).count() for tid in trip_ids}
    commissions=Commission.query.filter_by(operator_id=operator.id).order_by(Commission.created_at.desc()).limit(100).all()
    expenses=Expense.query.filter_by(operator_id=operator.id).order_by(Expense.expense_date.desc()).limit(100).all()
    payouts=OperatorPayout.query.filter_by(operator_id=operator.id).order_by(OperatorPayout.created_at.desc()).all()
    return render_template('admin_pro/operator_detail.html',operator=operator,buses=buses,drivers=drivers,trips=trips,bookings=bookings,commissions=commissions,expenses=expenses,payouts=payouts,trip_booking_counts=trip_booking_counts,
        commission_total=sum(x.commission_amount for x in commissions),expense_total=sum(x.amount for x in expenses))


@admin_pro.route('/admin/passengers')
@role_required('admin')
def passengers():
    rows=User.query.filter_by(role='passenger').order_by(User.created_at.desc()).all()
    return render_template('admin_pro/passengers.html', rows=rows)


@admin_pro.route('/admin/logs/<category>')
@role_required('admin')
def logs(category):
    if category not in ('security','booking','operator','general'):
        abort(404)
    rows=AuditLog.query.filter_by(category=category).order_by(AuditLog.created_at.desc()).limit(500).all()
    return render_template('admin_pro/logs.html', rows=rows, category=category)


@admin_pro.route('/admin/logs/export/<category>.csv')
@role_required('admin')
def export_logs(category):
    if category not in ('security','booking','operator','general','all'):
        abort(404)
    q=AuditLog.query
    if category!='all': q=q.filter_by(category=category)
    rows=q.order_by(AuditLog.created_at.desc()).all()
    out=StringIO(); w=csv.writer(out)
    w.writerow(['id','timestamp_utc','category','actor_id','action','detail','ip_address','target_type','target_id','before_value','after_value'])
    for x in rows:
        _csv_row(w,[x.id,x.created_at.isoformat() if x.created_at else '',x.category,x.actor_id,x.action,x.detail,x.ip_address,x.target_type,x.target_id,x.before_value,x.after_value])
    resp=make_response(out.getvalue()); resp.headers['Content-Type']='text/csv; charset=utf-8'
    resp.headers['Content-Disposition']=f'attachment; filename=busventure_{category}_audit_logs.csv'
    write_audit('audit_logs_exported','security',f'category={category}; rows={len(rows)}','audit_log',category)
    db.session.commit()
    return resp


@admin_pro.route('/admin/analytics/<section>')
@role_required('admin')
def analytics(section):
    allowed=('overview','revenue','bookings','operators','routes','fleet','expenses','commissions','refunds','reviews')
    if section not in allowed: abort(404)
    now=datetime.utcnow(); start=now.replace(day=1,hour=0,minute=0,second=0,microsecond=0)
    month_commission=db.session.query(func.coalesce(func.sum(Commission.commission_amount),0)).filter(Commission.created_at>=start).scalar() or 0
    month_revenue=db.session.query(func.coalesce(func.sum(Payment.amount),0)).filter(Payment.status=='success',Payment.created_at>=start).scalar() or 0
    day_start=now.replace(hour=0,minute=0,second=0,microsecond=0); week_start=day_start-timedelta(days=day_start.weekday()); year_start=now.replace(month=1,day=1,hour=0,minute=0,second=0,microsecond=0)
    daily_revenue=db.session.query(func.coalesce(func.sum(Payment.amount),0)).filter(Payment.status=='success',Payment.created_at>=day_start).scalar() or 0
    weekly_revenue=db.session.query(func.coalesce(func.sum(Payment.amount),0)).filter(Payment.status=='success',Payment.created_at>=week_start).scalar() or 0
    yearly_revenue=db.session.query(func.coalesce(func.sum(Payment.amount),0)).filter(Payment.status=='success',Payment.created_at>=year_start).scalar() or 0
    daily_commission=db.session.query(func.coalesce(func.sum(Commission.commission_amount),0)).filter(Commission.created_at>=day_start).scalar() or 0
    weekly_commission=db.session.query(func.coalesce(func.sum(Commission.commission_amount),0)).filter(Commission.created_at>=week_start).scalar() or 0
    yearly_commission=db.session.query(func.coalesce(func.sum(Commission.commission_amount),0)).filter(Commission.created_at>=year_start).scalar() or 0
    monthly=[]
    for offset in range(5,-1,-1):
        first=(now.replace(day=1)-timedelta(days=1)).replace(day=1) if offset==1 else None
        month_index=now.month-offset; year=now.year
        while month_index<=0: month_index+=12; year-=1
        a=now.replace(year=year,month=month_index,day=1,hour=0,minute=0,second=0,microsecond=0)
        b=now.replace(year=year+1,month=1,day=1,hour=0,minute=0,second=0,microsecond=0) if month_index==12 else a.replace(month=month_index+1)
        rev=db.session.query(func.coalesce(func.sum(Payment.amount),0)).filter(Payment.status=='success',Payment.created_at>=a,Payment.created_at<b).scalar() or 0
        com=db.session.query(func.coalesce(func.sum(Commission.commission_amount),0)).filter(Commission.created_at>=a,Commission.created_at<b).scalar() or 0
        monthly.append({'label':a.strftime('%b %Y'),'revenue':float(rev),'commission':float(com)})
    data={
      'section':section,'monthly':monthly,'month_commission':month_commission,'month_revenue':month_revenue,
      'daily_revenue':daily_revenue,'weekly_revenue':weekly_revenue,'yearly_revenue':yearly_revenue,
      'daily_commission':daily_commission,'weekly_commission':weekly_commission,'yearly_commission':yearly_commission,
      'booking_count':Booking.query.count(),'confirmed_bookings':Booking.query.filter_by(status='confirmed').count(),
      'cancelled_bookings':Booking.query.filter_by(status='cancelled').count(),
      'passengers':User.query.filter_by(role='passenger').count(),'operators':User.query.filter_by(role='operator').count(),
      'active_operators':User.query.filter_by(role='operator',status='approved').count(),
      'routes':BusRoute.query.count(),'buses':Bus.query.count(),'trips':Trip.query.count(),
      'expenses':db.session.query(func.coalesce(func.sum(Expense.amount),0)).scalar() or 0,
      'commission_total':db.session.query(func.coalesce(func.sum(Commission.commission_amount),0)).scalar() or 0,
      'pending_payouts':OperatorPayout.query.filter_by(status='pending').count(),
      'payout_rows':db.session.query(OperatorPayout,User).join(User,User.id==OperatorPayout.operator_id).order_by(OperatorPayout.created_at.desc()).limit(100).all(),
      'refund_requests':RefundRequest.query.count(),'reviews':Review.query.count(),
      'top_operators':db.session.query(User.name,func.count(Booking.id).label('n')).join(Bus,Bus.operator_id==User.id).join(Trip,Trip.bus_id==Bus.id).join(Booking,Booking.trip_id==Trip.id).filter(User.role=='operator').group_by(User.id).order_by(func.count(Booking.id).desc()).limit(8).all(),
      'top_routes':db.session.query(BusRoute.source,BusRoute.destination,func.count(Booking.id).label('n')).join(Trip,Trip.route_id==BusRoute.id).join(Booking,Booking.trip_id==Trip.id).group_by(BusRoute.id).order_by(func.count(Booking.id).desc()).limit(10).all(),
      'fleet_usage':db.session.query(Bus.name,Bus.number,func.count(Booking.id).label('n')).join(Trip,Trip.bus_id==Bus.id).join(Booking,Booking.trip_id==Trip.id).group_by(Bus.id).order_by(func.count(Booking.id).desc()).limit(10).all(),
      'expense_categories':db.session.query(Expense.category,func.coalesce(func.sum(Expense.amount),0)).group_by(Expense.category).all(),
      'refund_statuses':db.session.query(RefundRequest.status,func.count(RefundRequest.id)).group_by(RefundRequest.status).all(),
      'average_rating':db.session.query(func.avg(Review.rating)).scalar() or 0,
      'route_revenue':db.session.query(BusRoute.source,BusRoute.destination,func.coalesce(func.sum(Payment.amount),0)).join(Trip,Trip.route_id==BusRoute.id).join(Booking,Booking.trip_id==Trip.id).join(Payment,Payment.booking_id==Booking.id).filter(Payment.status=='success').group_by(BusRoute.id).order_by(func.sum(Payment.amount).desc()).limit(10).all(),
      'bus_revenue':db.session.query(Bus.name,Bus.number,func.coalesce(func.sum(Payment.amount),0)).join(Trip,Trip.bus_id==Bus.id).join(Booking,Booking.trip_id==Trip.id).join(Payment,Payment.booking_id==Booking.id).filter(Payment.status=='success').group_by(Bus.id).order_by(func.sum(Payment.amount).desc()).limit(10).all(),
      'operator_revenue':db.session.query(User.name,func.coalesce(func.sum(Commission.gross_amount),0),func.coalesce(func.sum(Commission.commission_amount),0)).join(Commission,Commission.operator_id==User.id).group_by(User.id).order_by(func.sum(Commission.gross_amount).desc()).limit(10).all(),
    }
    return render_template('admin_pro/analytics.html', data=data)


@admin_pro.route('/admin/settings', methods=['GET','POST'])
@role_required('admin')
def settings():
    defaults={'website_name':'BusVenture','accent':'red','operator_registration':'on','maintenance_mode':'off','passenger_booking':'on'}
    if request.method=='POST':
        values={k:(request.form.get(k,'off') if k in ('operator_registration','maintenance_mode','passenger_booking') else request.form.get(k,defaults[k]).strip()[:100]) for k in defaults}
        if values['accent'] not in ('red','blue','violet','green'): values['accent']='red'
        for key,value in values.items():
            item=PlatformSetting.query.filter_by(key=key).first()
            before=item.value if item else ''
            if item: item.value=value; item.updated_by=current_user.id; item.updated_at=datetime.utcnow()
            else: db.session.add(PlatformSetting(key=key,value=value,updated_by=current_user.id))
            write_audit('platform_setting_changed','security',key,'platform_setting',key,before,value)
        db.session.commit(); flash('Platform settings saved. These are application controls; maintenance mode does not stop the server process.', 'success')
        return redirect(url_for('admin_pro.settings'))
    saved={x.key:x.value for x in PlatformSetting.query.all()}
    defaults.update(saved)
    return render_template('admin_pro/settings.html', settings=defaults)


@admin_pro.route('/admin/fraud')
@role_required('admin')
def fraud():
    # Rule-based screening over available application records. It creates alerts, not findings of guilt.
    cutoff=datetime.utcnow()-timedelta(minutes=10)
    repeated=db.session.query(Booking.user_id,func.count(Booking.id).label('n')).filter(Booking.created_at>=cutoff).group_by(Booking.user_id).having(func.count(Booking.id)>=4).all()
    for user_id,n in repeated:
        title='Unusually frequent booking activity'
        exists=FraudAlert.query.filter_by(category='booking_pattern',related_user_id=user_id,status='open',title=title).first()
        if not exists:
            db.session.add(FraudAlert(category='booking_pattern',severity='medium',title=title,
                description=f'{n} booking records were created by one account within a 10-minute window. Review context before taking action.',related_user_id=user_id))
    # Additional transparent heuristics: these are review signals, not proof of fraud.
    cancel_cutoff=datetime.utcnow()-timedelta(hours=24)
    cancel_groups=db.session.query(Booking.user_id,func.count(Booking.id)).filter(Booking.status=='cancelled',Booking.cancelled_at>=cancel_cutoff).group_by(Booking.user_id).having(func.count(Booking.id)>=3).all()
    for user_id,n in cancel_groups:
        title='Repeated booking cancellations'
        if not FraudAlert.query.filter_by(category='cancellation_pattern',related_user_id=user_id,status='open',title=title).first():
            db.session.add(FraudAlert(category='cancellation_pattern',severity='medium',title=title,description=f'{n} cancelled bookings were recorded for this account in the last 24 hours. Review context before action.',related_user_id=user_id))
    coupon_groups=db.session.query(Booking.user_id,func.count(Booking.id)).filter(Booking.coupon_code!='',Booking.created_at>=cutoff).group_by(Booking.user_id).having(func.count(Booking.id)>=3).all()
    for user_id,n in coupon_groups:
        title='Unusually frequent coupon bookings'
        if not FraudAlert.query.filter_by(category='coupon_pattern',related_user_id=user_id,status='open',title=title).first():
            db.session.add(FraudAlert(category='coupon_pattern',severity='medium',title=title,description=f'{n} coupon-bearing bookings were created by this account in 10 minutes. Check eligibility and usage records.',related_user_id=user_id))
    duplicate_groups=db.session.query(Booking.user_id,Payment.amount,func.count(Payment.id)).join(Payment,Payment.booking_id==Booking.id).filter(Payment.status=='success',Payment.created_at>=cutoff).group_by(Booking.user_id,Payment.amount).having(func.count(Payment.id)>=2).all()
    for user_id,amount,n in duplicate_groups:
        title='Possible duplicate simulated payments'
        if not FraudAlert.query.filter_by(category='payment_pattern',related_user_id=user_id,status='open',title=title).first():
            db.session.add(FraudAlert(category='payment_pattern',severity='high',title=title,description=f'{n} successful simulated payment records with the same amount (₹{amount}) were recorded for one account in 10 minutes. Verify booking references; no real payment gateway is connected.',related_user_id=user_id))
    # New alert: bookings with large seat quantities (potential ticket scalping)
    large_seat_bookings=Booking.query.filter(Booking.status=='confirmed',Booking.total > 500,Booking.created_at>=cutoff).all()
    for booking in large_seat_bookings:
        if booking.seats and int(booking.seats) > 20:
            title='Large seat quantity booking'
            if not FraudAlert.query.filter_by(category='large_seat_pattern',related_booking_id=booking.id,status='open',title=title).first():
                db.session.add(FraudAlert(category='large_seat_pattern',severity='medium',title=title,description=f'Booking {booking.reference} recorded {booking.seats} seats, well above typical purchase size. Verify intent.',related_booking_id=booking.id,related_user_id=booking.user_id))
    # New alert: bookings created outside normal hours (suspicious timing)
    unusual_hour_bookings=Booking.query.filter(Booking.status=='confirmed',Booking.created_at>=cutoff).all()
    for booking in unusual_hour_bookings:
        hour=booking.created_at.hour if booking.created_at else 0
        if hour < 5 or hour > 23:
            title='Suspicious booking timing'
            if not FraudAlert.query.filter_by(category='unusual_time_pattern',related_booking_id=booking.id,status='open',title=title).first():
                db.session.add(FraudAlert(category='unusual_time_pattern',severity='low',title=title,description=f'Booking {booking.reference} created at {hour}:00 UTC, outside typical business hours. Verify booking legitimacy.',related_booking_id=booking.id,related_user_id=booking.user_id))
    operator_changes=AuditLog.query.filter(AuditLog.category=='operator',AuditLog.created_at>=cutoff).count()
    if operator_changes>=8 and not FraudAlert.query.filter_by(category='operator_activity',status='open',title='Unusually high operator/admin activity').first():
        db.session.add(FraudAlert(category='operator_activity',severity='low',title='Unusually high operator/admin activity',description=f'{operator_changes} operator-category events were logged in 10 minutes. Review the operator activity log.'))
    commission_changes=AuditLog.query.filter(AuditLog.action=='commission_rule_changed',AuditLog.created_at>=datetime.utcnow()-timedelta(hours=1)).count()
    if commission_changes>=3 and not FraudAlert.query.filter_by(category='commission_change',status='open',title='Frequent commission rule changes').first():
        db.session.add(FraudAlert(category='commission_change',severity='high',title='Frequent commission rule changes',description=f'{commission_changes} commission rule changes were recorded in the last hour. Verify that each change was authorised.'))
    failed=AuditLog.query.filter(AuditLog.category=='security',AuditLog.action=='login_failed',AuditLog.created_at>=cutoff).all()
    ip_counts={}
    for log in failed:
        if log.ip_address: ip_counts[log.ip_address]=ip_counts.get(log.ip_address,0)+1
    for ip,n in ip_counts.items():
        if n>=5 and not FraudAlert.query.filter_by(category='login_pattern',status='open',title='Repeated failed login attempts',description=f'{n} failed login events from IP {ip} in the last 10 minutes.').first():
            db.session.add(FraudAlert(category='login_pattern',severity='high',title='Repeated failed login attempts',description=f'{n} failed login events from IP {ip} in the last 10 minutes.'))
    db.session.commit()
    rows=FraudAlert.query.order_by(FraudAlert.created_at.desc()).limit(300).all()
    return render_template('admin_pro/fraud.html', rows=rows)


@admin_pro.route('/admin/fraud/<int:alert_id>/resolve', methods=['POST'])
@role_required('admin')
def resolve_fraud(alert_id):
    item=FraudAlert.query.get_or_404(alert_id)
    if item.status!='open': abort(400)
    item.status='resolved'; item.reviewed_by=current_user.id; item.reviewed_at=datetime.utcnow()
    item.resolution_note=request.form.get('resolution_note','').strip()[:500]
    write_audit('fraud_alert_resolved','security',f'alert={item.id}; {item.resolution_note}','fraud_alert',item.id,'open','resolved')
    db.session.commit(); flash('Alert marked as reviewed. This does not imply a confirmed fraud finding.', 'success')
    return redirect(url_for('admin_pro.fraud'))


@admin_pro.route('/admin/reports/<report>.csv')
@role_required('admin')
def export_report(report):
    out=StringIO(); w=csv.writer(out)
    if report=='commissions':
        w.writerow(['booking_reference','operator_id','gross_amount','percentage','commission_amount','operator_amount','created_at'])
        for x in Commission.query.order_by(Commission.created_at.desc()).all(): _csv_row(w,[x.booking.reference,x.operator_id,x.gross_amount,x.percentage,x.commission_amount,x.operator_amount,x.created_at])
    elif report=='expenses':
        from .models import Expense
        w.writerow(['operator_id','bus_id','trip_id','category','amount','expense_date','description'])
        for x in Expense.query.order_by(Expense.expense_date.desc()).all(): _csv_row(w,[x.operator_id,x.bus_id,x.trip_id,x.category,x.amount,x.expense_date,x.description])
    elif report=='payouts':
        w.writerow(['operator_id','amount','status','reference','created_at','completed_at'])
        for x in OperatorPayout.query.order_by(OperatorPayout.created_at.desc()).all(): _csv_row(w,[x.operator_id,x.amount,x.status,x.reference,x.created_at,x.completed_at])
    elif report=='refunds':
        w.writerow(['booking_id','user_id','amount','status','reason','created_at','reviewed_at'])
        for x in RefundRequest.query.order_by(RefundRequest.created_at.desc()).all(): _csv_row(w,[x.booking_id,x.user_id,x.amount,x.status,x.reason,x.created_at,x.reviewed_at])
    elif report=='passengers':
        w.writerow(['id','name','email','phone','status','created_at'])
        for x in User.query.filter_by(role='passenger').order_by(User.id).all(): _csv_row(w,[x.id,x.name,x.email,x.phone,x.status,x.created_at])
    elif report=='operators':
        w.writerow(['id','name','email','phone','status','created_at'])
        for x in User.query.filter_by(role='operator').order_by(User.id).all(): _csv_row(w,[x.id,x.name,x.email,x.phone,x.status,x.created_at])
    elif report=='buses':
        w.writerow(['id','operator_id','name','registration','type','seats','status'])
        for x in Bus.query.order_by(Bus.id).all(): _csv_row(w,[x.id,x.operator_id,x.name,x.number,x.bus_type,x.seats,x.vehicle_status])
    elif report=='trips':
        w.writerow(['id','bus_id','route_id','departure','arrival','status','fare'])
        for x in Trip.query.order_by(Trip.departure.desc()).all(): _csv_row(w,[x.id,x.bus_id,x.route_id,x.departure,x.arrival,x.status,x.fare])
    elif report=='bookings':
        w.writerow(['id','reference','passenger_id','trip_id','total','status','payment_status','created_at'])
        for x in Booking.query.order_by(Booking.created_at.desc()).all(): _csv_row(w,[x.id,x.reference,x.user_id,x.trip_id,x.total,x.status,x.payment_status,x.created_at])
    elif report=='revenue':
        w.writerow(['booking_reference','passenger_id','operator_id','route','bus','payment_amount','payment_status','payment_created_at'])
        rows=db.session.query(Booking,Payment,Bus,BusRoute).join(Payment,Payment.booking_id==Booking.id).join(Trip,Trip.id==Booking.trip_id).join(Bus,Bus.id==Trip.bus_id).join(BusRoute,BusRoute.id==Trip.route_id).order_by(Payment.created_at.desc()).all()
        for booking,payment,bus,route in rows: _csv_row(w,[booking.reference,booking.user_id,bus.operator_id,route.source+' -> '+route.destination,bus.number,payment.amount,payment.status,payment.created_at])
    elif report=='fraud':
        w.writerow(['id','category','severity','title','description','related_user_id','status','created_at','reviewed_at'])
        for x in FraudAlert.query.order_by(FraudAlert.created_at.desc()).all(): _csv_row(w,[x.id,x.category,x.severity,x.title,x.description,x.related_user_id,x.status,x.created_at,x.reviewed_at])
    else: abort(404)
    write_audit('report_exported','security',f'report={report}','report',report)
    db.session.commit()
    resp=make_response(out.getvalue()); resp.headers['Content-Type']='text/csv; charset=utf-8'; resp.headers['Content-Disposition']=f'attachment; filename=busventure_{report}.csv'
    return resp
