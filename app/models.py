from datetime import datetime, date
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(64), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='teacher')  # admin, counselor, teacher
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    uploaded_images = db.relationship('Image', backref='uploader', lazy='dynamic')
    acknowledged_warnings = db.relationship('Warning', backref='acknowledger', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'


class Class(db.Model):
    __tablename__ = 'classes'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    grade = db.Column(db.Integer, nullable=False)  # 7, 8, 9
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    users = db.relationship('User', backref='class_', lazy='dynamic')
    images = db.relationship('Image', backref='class_', lazy='dynamic')
    stress_records = db.relationship('StressRecord', backref='class_', lazy='dynamic')
    warnings = db.relationship('Warning', backref='class_', lazy='dynamic')


class Scene(db.Model):
    __tablename__ = 'scenes'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    code = db.Column(db.String(32), unique=True, nullable=False)
    base_stress = db.Column(db.Float, default=30.0)  # 场景基础压力值
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    images = db.relationship('Image', backref='scene', lazy='dynamic')


class Image(db.Model):
    __tablename__ = 'images'

    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    scene_id = db.Column(db.Integer, db.ForeignKey('scenes.id'), nullable=True)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(256), nullable=False)
    original_filename = db.Column(db.String(256), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    width = db.Column(db.Integer, nullable=True)
    height = db.Column(db.Integer, nullable=True)
    upload_time = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')  # pending, analyzing, completed, error
    error_message = db.Column(db.Text, nullable=True)

    analysis = db.relationship('ImageAnalysis', backref='image', uselist=False, cascade='all, delete-orphan')


class ImageAnalysis(db.Model):
    __tablename__ = 'image_analysis'

    id = db.Column(db.Integer, primary_key=True)
    image_id = db.Column(db.Integer, db.ForeignKey('images.id'), unique=True, nullable=False)

    # Behavioral scores
    crowd_density_score = db.Column(db.Float, default=0)
    activity_level_score = db.Column(db.Float, default=0)
    posture_score = db.Column(db.Float, default=0)
    behavioral_composite = db.Column(db.Float, default=0)

    # Environmental scores
    scene_type_score = db.Column(db.Float, default=0)
    detected_scene_id = db.Column(db.Integer, db.ForeignKey('scenes.id'), nullable=True)
    lighting_score = db.Column(db.Float, default=0)
    space_utilization_score = db.Column(db.Float, default=0)
    environmental_composite = db.Column(db.Float, default=0)

    # Text dimension scores
    ocr_text = db.Column(db.Text, nullable=True)
    stress_keywords_found = db.Column(db.Text, nullable=True)  # JSON string
    keyword_count = db.Column(db.Integer, default=0)
    text_stress_score = db.Column(db.Float, default=0)
    text_composite = db.Column(db.Float, default=0)

    # Final
    stress_index = db.Column(db.Float, default=0)
    warning_level = db.Column(db.String(10), default='green')
    analyzed_at = db.Column(db.DateTime, default=datetime.utcnow)

    detected_scene = db.relationship('Scene', foreign_keys=[detected_scene_id])


class StressRecord(db.Model):
    __tablename__ = 'stress_records'

    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    scene_id = db.Column(db.Integer, db.ForeignKey('scenes.id'), nullable=True)
    record_date = db.Column(db.Date, nullable=False)
    avg_stress_index = db.Column(db.Float, default=0)
    min_stress_index = db.Column(db.Float, default=0)
    max_stress_index = db.Column(db.Float, default=0)
    median_stress_index = db.Column(db.Float, default=0)
    sample_count = db.Column(db.Integer, default=0)
    warning_level = db.Column(db.String(10), default='green')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    scene = db.relationship('Scene')


class Warning(db.Model):
    __tablename__ = 'warnings'

    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    stress_record_id = db.Column(db.Integer, db.ForeignKey('stress_records.id'), nullable=True)
    image_analysis_id = db.Column(db.Integer, db.ForeignKey('image_analysis.id'), nullable=True)
    level = db.Column(db.String(10), nullable=False)  # green, yellow, orange, red
    title = db.Column(db.String(256), nullable=False)
    message = db.Column(db.Text, nullable=False)
    recommended_interventions = db.Column(db.Text, nullable=True)  # JSON array of IDs
    is_acknowledged = db.Column(db.Boolean, default=False)
    acknowledged_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    acknowledged_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    stress_record = db.relationship('StressRecord', foreign_keys=[stress_record_id])
    image_analysis = db.relationship('ImageAnalysis', foreign_keys=[image_analysis_id])


class Intervention(db.Model):
    __tablename__ = 'interventions'

    id = db.Column(db.Integer, primary_key=True)
    level = db.Column(db.String(10), nullable=False)  # green, yellow, orange, red
    category = db.Column(db.String(32), nullable=False)  # maintenance, activity, academic, counseling, systemic
    title = db.Column(db.String(256), nullable=False)
    summary = db.Column(db.Text, nullable=False)
    detailed_actions = db.Column(db.Text, nullable=False)
    priority = db.Column(db.Integer, default=1)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


def seed_data():
    """Initialize database with default scenes, interventions, and admin user."""
    if Scene.query.first() is None:
        scenes = [
            Scene(name='教室', code='classroom', base_stress=50,
                  description='日常上课场景，学生处于学习状态'),
            Scene(name='走廊', code='corridor', base_stress=30,
                  description='课间休息、通行区域'),
            Scene(name='操场', code='playground', base_stress=15,
                  description='体育活动与户外活动区域'),
            Scene(name='食堂', code='cafeteria', base_stress=25,
                  description='就餐与社交场景'),
            Scene(name='自习室', code='study_room', base_stress=60,
                  description='晚自习或自主复习场景'),
            Scene(name='宣传栏', code='bulletin_board', base_stress=45,
                  description='张贴通知、考试信息、标语区域'),
        ]
        for s in scenes:
            db.session.add(s)
        db.session.commit()

    if Intervention.query.first() is None:
        import json
        import os
        seed_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'interventions_seed.json')
        seed_path = os.path.abspath(seed_path)
        if os.path.exists(seed_path):
            with open(seed_path, 'r', encoding='utf-8') as f:
                interventions_data = json.load(f)
            for item in interventions_data:
                intervention = Intervention(
                    level=item['level'],
                    category=item['category'],
                    title=item['title'],
                    summary=item['summary'],
                    detailed_actions=item['detailed_actions'],
                    priority=item.get('priority', 1),
                )
                db.session.add(intervention)
            db.session.commit()

    if User.query.first() is None:
        admin = User(
            username='admin',
            display_name='系统管理员',
            role='admin',
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
