from datetime import datetime
from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Warning

warnings_bp = Blueprint('warnings', __name__)


@warnings_bp.route('/warnings')
@login_required
def list_warnings():
    return render_template('warnings.html')


# ---- API ----

@warnings_bp.route('/api/warnings', methods=['GET'])
@login_required
def api_list_warnings():
    query = Warning.query

    level = request.args.get('level')
    class_id = request.args.get('class_id', type=int)
    acknowledged = request.args.get('acknowledged', type=int)

    if level:
        query = query.filter_by(level=level)
    if class_id:
        query = query.filter_by(class_id=class_id)
    if acknowledged is not None:
        query = query.filter_by(is_acknowledged=bool(acknowledged))

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)

    pagination = query.order_by(Warning.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'warnings': [{
            'id': w.id,
            'class_id': w.class_id,
            'class_name': w.class_.name if w.class_ else None,
            'level': w.level,
            'title': w.title,
            'message': w.message,
            'recommended_interventions': w.recommended_interventions,
            'is_acknowledged': w.is_acknowledged,
            'acknowledged_by': w.acknowledged_by,
            'acknowledged_at': w.acknowledged_at.isoformat() if w.acknowledged_at else None,
            'created_at': w.created_at.isoformat(),
        } for w in pagination.items],
        'page': pagination.page,
        'pages': pagination.pages,
        'total': pagination.total,
    })


@warnings_bp.route('/api/warnings/<int:warning_id>', methods=['GET'])
@login_required
def api_get_warning(warning_id):
    w = Warning.query.get_or_404(warning_id)
    return jsonify({
        'id': w.id,
        'class_id': w.class_id,
        'class_name': w.class_.name if w.class_ else None,
        'level': w.level,
        'title': w.title,
        'message': w.message,
        'recommended_interventions': w.recommended_interventions,
        'is_acknowledged': w.is_acknowledged,
        'created_at': w.created_at.isoformat(),
    })


@warnings_bp.route('/api/warnings/<int:warning_id>/acknowledge', methods=['PUT', 'POST'])
@login_required
def api_acknowledge_warning(warning_id):
    w = Warning.query.get_or_404(warning_id)
    w.is_acknowledged = True
    w.acknowledged_by = current_user.id
    w.acknowledged_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'message': '已标记为已处理'})


@warnings_bp.route('/api/warnings/stats')
@login_required
def api_warning_stats():
    levels = ['green', 'yellow', 'orange', 'red']
    stats = {}
    for level in levels:
        stats[level] = Warning.query.filter_by(level=level, is_acknowledged=False).count()
    stats['total'] = sum(stats.values())
    return jsonify(stats)
