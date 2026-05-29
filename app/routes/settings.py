from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from functools import wraps
from app import db
from app.models import Class, Scene, User

settings_bp = Blueprint('settings', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_admin():
            return jsonify({'error': '需要管理员权限'}), 403
        return f(*args, **kwargs)
    return decorated


@settings_bp.route('/settings')
@login_required
@admin_required
def classes():
    return render_template('settings.html')


# ---- Classes API ----

@settings_bp.route('/api/classes', methods=['GET'])
@login_required
def api_list_classes():
    class_list = Class.query.order_by(Class.grade, Class.name).all()
    return jsonify({
        'classes': [{
            'id': c.id,
            'name': c.name,
            'grade': c.grade,
            'description': c.description,
        } for c in class_list]
    })


@settings_bp.route('/api/classes', methods=['POST'])
@login_required
@admin_required
def api_create_class():
    data = request.get_json()
    if not data or not data.get('name') or not data.get('grade'):
        return jsonify({'error': '班级名称和年级为必填项'}), 400
    c = Class(name=data['name'], grade=int(data['grade']), description=data.get('description', ''))
    db.session.add(c)
    db.session.commit()
    return jsonify({'id': c.id, 'name': c.name}), 201


@settings_bp.route('/api/classes/<int:class_id>', methods=['PUT'])
@login_required
@admin_required
def api_update_class(class_id):
    c = Class.query.get_or_404(class_id)
    data = request.get_json()
    if data.get('name'):
        c.name = data['name']
    if data.get('grade'):
        c.grade = int(data['grade'])
    if 'description' in data:
        c.description = data['description']
    db.session.commit()
    return jsonify({'message': '已更新'})


@settings_bp.route('/api/classes/<int:class_id>', methods=['DELETE'])
@login_required
@admin_required
def api_delete_class(class_id):
    c = Class.query.get_or_404(class_id)
    db.session.delete(c)
    db.session.commit()
    return jsonify({'message': '已删除'})


# ---- Scenes API ----

@settings_bp.route('/api/scenes', methods=['GET'])
@login_required
def api_list_scenes():
    scene_list = Scene.query.all()
    return jsonify({
        'scenes': [{
            'id': s.id,
            'name': s.name,
            'code': s.code,
            'base_stress': s.base_stress,
            'description': s.description,
        } for s in scene_list]
    })


@settings_bp.route('/api/scenes/<int:scene_id>', methods=['PUT'])
@login_required
@admin_required
def api_update_scene(scene_id):
    s = Scene.query.get_or_404(scene_id)
    data = request.get_json()
    if data.get('name'):
        s.name = data['name']
    if data.get('base_stress') is not None:
        s.base_stress = float(data['base_stress'])
    if 'description' in data:
        s.description = data['description']
    db.session.commit()
    return jsonify({'message': '已更新'})


# ---- Users API ----

@settings_bp.route('/api/users', methods=['GET'])
@login_required
@admin_required
def api_list_users():
    user_list = User.query.all()
    return jsonify({
        'users': [{
            'id': u.id,
            'username': u.username,
            'display_name': u.display_name,
            'role': u.role,
            'class_id': u.class_id,
            'class_name': u.class_.name if u.class_ else None,
            'is_active': u.is_active,
        } for u in user_list]
    })


@settings_bp.route('/api/users', methods=['POST'])
@login_required
@admin_required
def api_create_user():
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'error': '用户名和密码为必填项'}), 400
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': '用户名已存在'}), 400
    u = User(
        username=data['username'],
        display_name=data.get('display_name', data['username']),
        role=data.get('role', 'teacher'),
        class_id=data.get('class_id'),
    )
    u.set_password(data['password'])
    db.session.add(u)
    db.session.commit()
    return jsonify({'id': u.id, 'username': u.username}), 201


@settings_bp.route('/api/users/<int:user_id>', methods=['PUT'])
@login_required
@admin_required
def api_update_user(user_id):
    u = User.query.get_or_404(user_id)
    data = request.get_json()
    if data.get('display_name'):
        u.display_name = data['display_name']
    if data.get('role'):
        u.role = data['role']
    if 'class_id' in data:
        u.class_id = data['class_id']
    if data.get('password'):
        u.set_password(data['password'])
    if 'is_active' in data:
        u.is_active = bool(data['is_active'])
    db.session.commit()
    return jsonify({'message': '已更新'})


@settings_bp.route('/api/users/<int:user_id>', methods=['DELETE'])
@login_required
@admin_required
def api_delete_user(user_id):
    u = User.query.get_or_404(user_id)
    db.session.delete(u)
    db.session.commit()
    return jsonify({'message': '已删除'})
