"""
Warning Engine - Generates warnings based on stress analysis results.
Monitors for threshold crossings and creates actionable alerts.
"""

import json
from datetime import datetime
from app import db
from app.models import StressRecord, Warning, Intervention


def generate_warnings(class_id=None):
    """
    Generate warnings for stress records that exceed thresholds.
    Checks all stress records and creates warnings for yellow/orange/red levels.

    Args:
        class_id: Optional class ID to scope the check.
    """
    query = StressRecord.query
    if class_id:
        query = query.filter_by(class_id=class_id)

    records = query.order_by(StressRecord.record_date.desc()).all()

    warning_map = {
        'yellow': {'title': '班级压力升高，建议关注', 'level': 'yellow'},
        'orange': {'title': '班级压力显著偏高，建议干预', 'level': 'orange'},
        'red': {'title': '班级压力已达警戒水平，立即行动', 'level': 'red'},
    }

    for record in records:
        level = record.warning_level
        if level not in warning_map:
            continue

        # Check if warning already exists for this record
        existing = Warning.query.filter_by(
            stress_record_id=record.id,
            class_id=record.class_id,
            level=level,
        ).first()
        if existing:
            continue

        info = warning_map[level]
        class_name = record.class_.name if record.class_ else '未知班级'

        # Find matching interventions
        interventions = Intervention.query.filter_by(
            level=level, is_active=True
        ).order_by(Intervention.priority).all()
        intervention_ids = [i.id for i in interventions]

        # Build message
        message = (
            f"{class_name} {record.record_date.strftime('%m月%d日')} "
            f"压力指数 {record.avg_stress_index}，"
            f"样本数 {record.sample_count}。"
        )

        if level == 'yellow':
            message += '建议班主任关注班级整体状态，适当安排放松活动。'
        elif level == 'orange':
            message += '建议心理教师介入，启动团体辅导，减轻学业负荷。'
        elif level == 'red':
            message += '请立即启动系统性干预措施，心理教师与班主任协同处理。'

        warning = Warning(
            class_id=record.class_id,
            stress_record_id=record.id,
            level=level,
            title=info['title'],
            message=message,
            recommended_interventions=json.dumps(intervention_ids),
            created_at=datetime.utcnow(),
        )
        db.session.add(warning)

    db.session.commit()
