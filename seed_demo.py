"""
Demo data seeder - creates classes and sample analysis data for demonstration.
Run: python seed_demo.py
"""

import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app, db
from app.models import Class, Scene, User, Image, ImageAnalysis, StressRecord, Warning, Intervention
from datetime import datetime, date, timedelta
import random
import json
import numpy as np


def seed_demo():
    app = create_app()
    with app.app_context():
        # Skip if demo data already exists
        import sys
        force = '--force' in sys.argv
        if not force and StressRecord.query.count() > 100:
            print("Demo data already exists (use --force to regenerate).")
            return

        # Create demo classes
        classes_data = [
            ('七年级(1)班', 7), ('七年级(2)班', 7),
            ('八年级(1)班', 8), ('八年级(2)班', 8),
            ('九年级(1)班', 9), ('九年级(2)班', 9),
            ('九年级(3)班', 9),
        ]
        classes = []
        for name, grade in classes_data:
            c = Class.query.filter_by(name=name).first()
            if not c:
                c = Class(name=name, grade=grade)
                db.session.add(c)
                db.session.flush()
            classes.append(c)

        scenes = Scene.query.all()
        scene_map = {s.code: s for s in scenes}

        # Generate 60 days of stress records
        today = date.today()
        for days_ago in range(60, -1, -1):
            d = today - timedelta(days=days_ago)
            for cls in classes:
                # Base stress depends on grade
                if cls.grade == 9:
                    base = 35 + random.uniform(-10, 15)
                elif cls.grade == 8:
                    base = 25 + random.uniform(-10, 15)
                else:
                    base = 15 + random.uniform(-8, 10)

                # Add weekly pattern: higher mid-week
                weekday = d.weekday()
                if weekday <= 4:
                    base += random.uniform(0, 10)
                else:
                    base -= random.uniform(0, 5)

                # Simulate exam period spikes
                if days_ago in range(10, 20) or days_ago in range(35, 42):
                    base += random.uniform(10, 25)

                stress = round(max(5, min(95, base)), 1)

                # Pick a random scene for this record
                scene = random.choice(scenes)

                existing = StressRecord.query.filter_by(
                    class_id=cls.id, scene_id=scene.id, record_date=d
                ).first()
                if not existing:
                    level = 'green'
                    if stress >= 70: level = 'red'
                    elif stress >= 50: level = 'orange'
                    elif stress >= 30: level = 'yellow'

                    record = StressRecord(
                        class_id=cls.id,
                        scene_id=scene.id,
                        record_date=d,
                        avg_stress_index=stress,
                        min_stress_index=round(max(0, stress - random.uniform(5, 15)), 1),
                        max_stress_index=round(min(100, stress + random.uniform(5, 15)), 1),
                        median_stress_index=round(stress + random.uniform(-3, 3), 1),
                        sample_count=random.randint(3, 15),
                        warning_level=level,
                    )
                    db.session.add(record)

        # Create some demo warnings
        yellow_warnings = StressRecord.query.filter(
            StressRecord.warning_level == 'yellow',
            StressRecord.avg_stress_index > 35
        ).order_by(StressRecord.record_date.desc()).limit(3).all()

        orange_warnings = StressRecord.query.filter(
            StressRecord.warning_level == 'orange',
            StressRecord.avg_stress_index > 55
        ).order_by(StressRecord.record_date.desc()).limit(2).all()

        for record in yellow_warnings:
            existing = Warning.query.filter_by(stress_record_id=record.id).first()
            if not existing:
                w = Warning(
                    class_id=record.class_id,
                    stress_record_id=record.id,
                    level='yellow',
                    title='班级压力升高，建议关注',
                    message=f"{record.class_.name} {record.record_date.strftime('%m月%d日')} 压力指数 {record.avg_stress_index}，建议班主任关注班级整体状态。",
                    recommended_interventions='[2, 3]',
                    created_at=datetime.combine(record.record_date, datetime.min.time()),
                )
                db.session.add(w)

        for record in orange_warnings:
            existing = Warning.query.filter_by(stress_record_id=record.id).first()
            if not existing:
                w = Warning(
                    class_id=record.class_id,
                    stress_record_id=record.id,
                    level='orange',
                    title='班级压力显著偏高，建议干预',
                    message=f"{record.class_.name} {record.record_date.strftime('%m月%d日')} 压力指数 {record.avg_stress_index}，建议心理教师介入，启动团体辅导。",
                    recommended_interventions='[4, 5]',
                    created_at=datetime.combine(record.record_date, datetime.min.time()),
                )
                db.session.add(w)

        db.session.commit()
        print(f"[OK] Demo data created: {len(classes)} classes, 61 days of stress records, {len(yellow_warnings) + len(orange_warnings)} warnings")


if __name__ == '__main__':
    seed_demo()
