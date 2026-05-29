from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Intervention

interventions_bp = Blueprint('interventions', __name__)


@interventions_bp.route('/interventions')
@login_required
def list_interventions():
    return render_template('interventions.html')


# ---- API ----

@interventions_bp.route('/api/interventions', methods=['GET'])
@login_required
def api_list_interventions():
    query = Intervention.query.filter_by(is_active=True)

    level = request.args.get('level')
    category = request.args.get('category')
    search = request.args.get('search', '').strip()

    if level and level != 'all':
        query = query.filter_by(level=level)
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(
            Intervention.title.contains(search) |
            Intervention.summary.contains(search) |
            Intervention.detailed_actions.contains(search)
        )

    interventions = query.order_by(Intervention.priority, Intervention.id).all()

    return jsonify({
        'interventions': [{
            'id': i.id,
            'level': i.level,
            'category': i.category,
            'title': i.title,
            'summary': i.summary,
            'detailed_actions': i.detailed_actions,
            'priority': i.priority,
        } for i in interventions]
    })


@interventions_bp.route('/api/interventions/<int:intervention_id>', methods=['GET'])
@login_required
def api_get_intervention(intervention_id):
    i = Intervention.query.get_or_404(intervention_id)
    return jsonify({
        'id': i.id,
        'level': i.level,
        'category': i.category,
        'title': i.title,
        'summary': i.summary,
        'detailed_actions': i.detailed_actions,
        'priority': i.priority,
    })


@interventions_bp.route('/api/interventions', methods=['POST'])
@login_required
def api_create_intervention():
    if not current_user.is_admin():
        return jsonify({'error': '需要管理员权限'}), 403

    data = request.get_json()
    if not data or not data.get('title') or not data.get('level'):
        return jsonify({'error': '标题和等级为必填项'}), 400

    i = Intervention(
        level=data['level'],
        category=data.get('category', 'activity'),
        title=data['title'],
        summary=data.get('summary', ''),
        detailed_actions=data.get('detailed_actions', ''),
        priority=data.get('priority', 1),
    )
    db.session.add(i)
    db.session.commit()
    return jsonify({'id': i.id, 'title': i.title}), 201


@interventions_bp.route('/api/interventions/<int:intervention_id>', methods=['PUT'])
@login_required
def api_update_intervention(intervention_id):
    if not current_user.is_admin():
        return jsonify({'error': '需要管理员权限'}), 403

    i = Intervention.query.get_or_404(intervention_id)
    data = request.get_json()
    if data.get('title'):
        i.title = data['title']
    if data.get('level'):
        i.level = data['level']
    if data.get('category'):
        i.category = data['category']
    if data.get('summary'):
        i.summary = data['summary']
    if data.get('detailed_actions'):
        i.detailed_actions = data['detailed_actions']
    if 'priority' in data:
        i.priority = int(data['priority'])
    db.session.commit()
    return jsonify({'message': '已更新'})


@interventions_bp.route('/api/interventions/<int:intervention_id>', methods=['DELETE'])
@login_required
def api_delete_intervention(intervention_id):
    if not current_user.is_admin():
        return jsonify({'error': '需要管理员权限'}), 403

    i = Intervention.query.get_or_404(intervention_id)
    i.is_active = False
    db.session.commit()
    return jsonify({'message': '已删除'})
