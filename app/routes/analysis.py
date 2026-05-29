from datetime import datetime, date, timedelta
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Image, ImageAnalysis, StressRecord, Class, Scene
from app.utils.stats import determine_warning_level

analysis_bp = Blueprint('analysis', __name__, url_prefix='/api')


@analysis_bp.route('/analysis/<int:image_id>')
@login_required
def get_analysis(image_id):
    analysis = ImageAnalysis.query.filter_by(image_id=image_id).first()
    if not analysis:
        return jsonify({'status': 'not_analyzed'})
    return jsonify({
        'stress_index': analysis.stress_index,
        'warning_level': analysis.warning_level,
        'behavioral': {
            'crowd_density': analysis.crowd_density_score,
            'activity_level': analysis.activity_level_score,
            'posture': analysis.posture_score,
            'composite': analysis.behavioral_composite,
        },
        'environmental': {
            'scene_type': analysis.scene_type_score,
            'detected_scene_id': analysis.detected_scene_id,
            'lighting': analysis.lighting_score,
            'space_utilization': analysis.space_utilization_score,
            'composite': analysis.environmental_composite,
        },
        'text': {
            'ocr_text': analysis.ocr_text,
            'keywords': analysis.stress_keywords_found,
            'keyword_count': analysis.keyword_count,
            'score': analysis.text_stress_score,
            'composite': analysis.text_composite,
        },
        'analyzed_at': analysis.analyzed_at.isoformat() if analysis.analyzed_at else None,
    })


@analysis_bp.route('/images/<int:image_id>/analyze', methods=['POST'])
@login_required
def analyze_image(image_id):
    """Trigger full analysis pipeline for a single image."""
    image = Image.query.get_or_404(image_id)
    image.status = 'analyzing'
    db.session.commit()

    try:
        from app.services.stress_calculator import analyze_image_pipeline
        result = analyze_image_pipeline(image)

        # Check if analysis already exists
        analysis = ImageAnalysis.query.filter_by(image_id=image_id).first()
        if analysis:
            db.session.delete(analysis)
            db.session.flush()

        analysis = ImageAnalysis(
            image_id=image_id,
            crowd_density_score=result['crowd_density_score'],
            activity_level_score=result['activity_level_score'],
            posture_score=result['posture_score'],
            behavioral_composite=result['behavioral_composite'],
            scene_type_score=result['scene_type_score'],
            detected_scene_id=result.get('detected_scene_id'),
            lighting_score=result['lighting_score'],
            space_utilization_score=result['space_utilization_score'],
            environmental_composite=result['environmental_composite'],
            ocr_text=result.get('ocr_text'),
            stress_keywords_found=result.get('stress_keywords_found'),
            keyword_count=result.get('keyword_count', 0),
            text_stress_score=result.get('text_stress_score', 0),
            text_composite=result.get('text_composite', 0),
            stress_index=result['stress_index'],
            warning_level=result['warning_level'],
            analyzed_at=datetime.utcnow(),
        )
        db.session.add(analysis)

        image.status = 'completed'
        image.error_message = None
        db.session.commit()

        # Generate daily aggregate and warnings
        _update_daily_stress(image.class_id)
        from app.services.warning_engine import generate_warnings
        generate_warnings(image.class_id)

        return jsonify({
            'stress_index': result['stress_index'],
            'warning_level': result['warning_level'],
        })

    except Exception as e:
        image.status = 'error'
        image.error_message = str(e)
        db.session.commit()
        return jsonify({'error': str(e)}), 500


@analysis_bp.route('/images/batch-analyze', methods=['POST'])
@login_required
def batch_analyze():
    data = request.get_json()
    image_ids = data.get('image_ids', [])
    if not image_ids:
        return jsonify({'error': '请选择要分析的图片'}), 400

    results = []
    for img_id in image_ids:
        try:
            image = Image.query.get(img_id)
            if image and image.status != 'analyzing':
                image.status = 'analyzing'
                db.session.commit()

                from app.services.stress_calculator import analyze_image_pipeline
                result = analyze_image_pipeline(image)

                analysis = ImageAnalysis.query.filter_by(image_id=img_id).first()
                if analysis:
                    db.session.delete(analysis)
                    db.session.flush()

                analysis = ImageAnalysis(
                    image_id=img_id,
                    crowd_density_score=result['crowd_density_score'],
                    activity_level_score=result['activity_level_score'],
                    posture_score=result['posture_score'],
                    behavioral_composite=result['behavioral_composite'],
                    scene_type_score=result['scene_type_score'],
                    detected_scene_id=result.get('detected_scene_id'),
                    lighting_score=result['lighting_score'],
                    space_utilization_score=result['space_utilization_score'],
                    environmental_composite=result['environmental_composite'],
                    ocr_text=result.get('ocr_text'),
                    stress_keywords_found=result.get('stress_keywords_found'),
                    keyword_count=result.get('keyword_count', 0),
                    text_stress_score=result.get('text_stress_score', 0),
                    text_composite=result.get('text_composite', 0),
                    stress_index=result['stress_index'],
                    warning_level=result['warning_level'],
                    analyzed_at=datetime.utcnow(),
                )
                db.session.add(analysis)

                image.status = 'completed'
                image.error_message = None
                db.session.commit()

                results.append({'id': img_id, 'stress_index': result['stress_index'], 'status': 'ok'})

                # Update daily aggregate
                _update_daily_stress(image.class_id)

            else:
                results.append({'id': img_id, 'status': 'skipped'})

        except Exception as e:
            results.append({'id': img_id, 'status': 'error', 'error': str(e)})
            img = Image.query.get(img_id)
            if img:
                img.status = 'error'
                img.error_message = str(e)
                db.session.commit()

    # Generate warnings after batch
    from app.services.warning_engine import generate_warnings
    generate_warnings()

    return jsonify({'results': results})


@analysis_bp.route('/analysis/records')
@login_required
def get_analysis_records():
    """Get aggregated stress records for monitoring page."""
    class_id = request.args.get('class_id', type=int)
    scene_id = request.args.get('scene_id', type=int)
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    query = StressRecord.query
    if class_id:
        query = query.filter_by(class_id=class_id)
    if scene_id:
        query = query.filter_by(scene_id=scene_id)
    if date_from:
        query = query.filter(StressRecord.record_date >= datetime.strptime(date_from, '%Y-%m-%d').date())
    if date_to:
        query = query.filter(StressRecord.record_date <= datetime.strptime(date_to, '%Y-%m-%d').date())

    if not date_from and not date_to:
        query = query.filter(StressRecord.record_date >= date.today() - timedelta(days=30))

    records = query.order_by(StressRecord.record_date.desc(), StressRecord.class_id).limit(100).all()

    return jsonify({
        'records': [{
            'id': r.id,
            'date': r.record_date.isoformat(),
            'class_id': r.class_id,
            'class_name': r.class_.name if r.class_ else None,
            'scene_id': r.scene_id,
            'scene_name': r.scene.name if r.scene else None,
            'avg_stress': r.avg_stress_index,
            'min_stress': r.min_stress_index,
            'max_stress': r.max_stress_index,
            'sample_count': r.sample_count,
            'warning_level': r.warning_level,
        } for r in records]
    })


def _update_daily_stress(class_id):
    """Aggregate today's analysis results into StressRecord."""
    today = date.today()

    # Get all completed analyses for this class today
    analyses = db.session.query(ImageAnalysis).join(
        Image, ImageAnalysis.image_id == Image.id
    ).filter(
        Image.class_id == class_id,
        Image.status == 'completed',
        db.func.date(ImageAnalysis.analyzed_at) == today,
    ).all()

    if not analyses:
        return

    stress_values = [a.stress_index for a in analyses]

    import numpy as np
    from app.utils.stats import determine_warning_level

    # Group by scene
    from collections import defaultdict
    scene_data = defaultdict(list)
    for a in analyses:
        img = Image.query.get(a.image_id)
        sid = img.scene_id or 0
        scene_data[sid].append(a.stress_index)

    for scene_id, values in scene_data.items():
        record = StressRecord.query.filter_by(
            class_id=class_id,
            scene_id=scene_id if scene_id > 0 else None,
            record_date=today,
        ).first()

        if record:
            record.avg_stress_index = round(float(np.mean(values)), 1)
            record.min_stress_index = round(float(np.min(values)), 1)
            record.max_stress_index = round(float(np.max(values)), 1)
            record.median_stress_index = round(float(np.median(values)), 1)
            record.sample_count = len(values)
            record.warning_level = determine_warning_level(record.avg_stress_index)
        else:
            record = StressRecord(
                class_id=class_id,
                scene_id=scene_id if scene_id > 0 else None,
                record_date=today,
                avg_stress_index=round(float(np.mean(values)), 1),
                min_stress_index=round(float(np.min(values)), 1),
                max_stress_index=round(float(np.max(values)), 1),
                median_stress_index=round(float(np.median(values)), 1),
                sample_count=len(values),
                warning_level=determine_warning_level(float(np.mean(values))),
            )
            db.session.add(record)

    db.session.commit()
