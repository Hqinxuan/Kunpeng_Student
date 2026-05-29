from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Image, ImageAnalysis, StressRecord, Warning, Class, Scene
from app.utils.stats import determine_warning_level

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    return render_template('dashboard.html')


@dashboard_bp.route('/monitoring')
@login_required
def monitoring():
    return render_template('monitoring.html')


# ---- Dashboard API ----

@dashboard_bp.route('/api/dashboard/summary')
@login_required
def api_summary():
    total_images = Image.query.filter_by(status='completed').count()
    # Prefer StressRecord average for demo data, fallback to ImageAnalysis
    avg_from_records = db.session.query(db.func.avg(StressRecord.avg_stress_index)).scalar()
    avg_from_analysis = db.session.query(db.func.avg(ImageAnalysis.stress_index)).scalar()
    avg_stress = avg_from_records or avg_from_analysis or 0
    active_warnings = Warning.query.filter_by(is_acknowledged=False).count()
    classes_monitored = Class.query.count()

    return jsonify({
        'total_images': total_images,
        'avg_stress': round(float(avg_stress), 1),
        'active_warnings': active_warnings,
        'classes_monitored': classes_monitored,
    })


@dashboard_bp.route('/api/dashboard/trend')
@login_required
def api_trend():
    days = request.args.get('days', 30, type=int)
    class_id = request.args.get('class_id', type=int)

    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)

    query = StressRecord.query.filter(
        StressRecord.record_date >= start_date,
        StressRecord.record_date <= end_date,
    )
    if class_id:
        query = query.filter_by(class_id=class_id)

    records = query.order_by(StressRecord.record_date).all()

    # Build a complete date range
    labels = []
    values = []
    record_map = {r.record_date: r.avg_stress_index for r in records}

    d = start_date
    while d <= end_date:
        labels.append(d.strftime('%m-%d'))
        values.append(round(float(record_map.get(d, 0)), 1))
        d += timedelta(days=1)

    return jsonify({'labels': labels, 'values': values})


@dashboard_bp.route('/api/dashboard/class-compare')
@login_required
def api_class_compare():
    classes = Class.query.order_by(Class.grade, Class.name).all()
    labels = []
    values = []

    today = date.today()
    for c in classes:
        record = StressRecord.query.filter_by(
            class_id=c.id, record_date=today
        ).order_by(StressRecord.created_at.desc()).first()
        if not record:
            record = StressRecord.query.filter_by(
                class_id=c.id
            ).order_by(StressRecord.created_at.desc()).first()
        labels.append(c.name)
        values.append(round(float(record.avg_stress_index if record else 0), 1))

    return jsonify({'labels': labels, 'values': values})


@dashboard_bp.route('/api/dashboard/scene-breakdown')
@login_required
def api_scene_breakdown():
    scenes = Scene.query.all()
    labels = []
    values = []

    for s in scenes:
        count = ImageAnalysis.query.join(
            Image, ImageAnalysis.image_id == Image.id
        ).filter(
            Image.scene_id == s.id
        ).count()

        if count > 0:
            avg_stress = db.session.query(
                db.func.avg(ImageAnalysis.stress_index)
            ).join(
                Image, ImageAnalysis.image_id == Image.id
            ).filter(
                Image.scene_id == s.id
            ).scalar() or 0

            labels.append(s.name)
            values.append(round(float(avg_stress), 1))

    return jsonify({'labels': labels, 'values': values})


# ---- Monitoring Data API ----

@dashboard_bp.route('/api/analysis/class/<int:class_id>')
@login_required
def api_class_analysis(class_id):
    records = StressRecord.query.filter_by(class_id=class_id)\
        .order_by(StressRecord.record_date.desc())\
        .limit(30).all()

    return jsonify({
        'records': [{
            'date': r.record_date.isoformat(),
            'avg_stress': r.avg_stress_index,
            'min_stress': r.min_stress_index,
            'max_stress': r.max_stress_index,
            'sample_count': r.sample_count,
            'warning_level': r.warning_level,
        } for r in records]
    })


@dashboard_bp.route('/api/analysis/class/<int:class_id>/trend')
@login_required
def api_class_trend(class_id):
    days = request.args.get('days', 30, type=int)
    scene_id = request.args.get('scene_id', type=int)

    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)

    query = StressRecord.query.filter(
        StressRecord.class_id == class_id,
        StressRecord.record_date >= start_date,
        StressRecord.record_date <= end_date,
    )
    if scene_id:
        query = query.filter_by(scene_id=scene_id)

    records = query.order_by(StressRecord.record_date).all()

    labels = []
    values = []
    record_map = {(r.record_date, r.scene_id): r.avg_stress_index for r in records}

    d = start_date
    while d <= end_date:
        labels.append(d.strftime('%m-%d'))
        key = (d, scene_id) if scene_id else None
        if key and key in record_map:
            values.append(round(float(record_map[key]), 1))
        else:
            # fallback: any record for this date
            day_records = [r for r in records if r.record_date == d]
            values.append(round(float(day_records[0].avg_stress_index), 1) if day_records else 0)
        d += timedelta(days=1)

    return jsonify({'labels': labels, 'values': values})
