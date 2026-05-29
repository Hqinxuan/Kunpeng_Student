import os
from datetime import datetime, date
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from app import db
from app.models import Image
from app.utils.image_helpers import allowed_file, save_upload, delete_upload

images_bp = Blueprint('images', __name__)


@images_bp.route('/images')
@login_required
def list_images():
    return render_template('images_list.html')


@images_bp.route('/images/<int:image_id>')
@login_required
def image_detail(image_id):
    return render_template('image_detail.html', image_id=image_id)


# ---- API ----

@images_bp.route('/api/images', methods=['GET'])
@login_required
def api_list_images():
    query = Image.query

    class_id = request.args.get('class_id', type=int)
    scene_id = request.args.get('scene_id', type=int)
    status = request.args.get('status')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    if class_id:
        query = query.filter_by(class_id=class_id)
    if scene_id:
        query = query.filter_by(scene_id=scene_id)
    if status:
        query = query.filter_by(status=status)
    if date_from:
        query = query.filter(Image.upload_time >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(Image.upload_time <= datetime.strptime(date_to, '%Y-%m-%d') + __import__('datetime').timedelta(days=1))

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)

    pagination = query.order_by(Image.upload_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    images = []
    for img in pagination.items:
        images.append({
            'id': img.id,
            'class_id': img.class_id,
            'class_name': img.class_.name if img.class_ else None,
            'scene_id': img.scene_id,
            'scene_name': img.scene.name if img.scene else None,
            'filename': img.filename,
            'original_filename': img.original_filename,
            'file_path': img.file_path.replace(os.sep, '/'),
            'file_size': img.file_size,
            'width': img.width,
            'height': img.height,
            'upload_time': img.upload_time.isoformat(),
            'status': img.status,
            'error_message': img.error_message,
        })

    return jsonify({
        'images': images,
        'page': pagination.page,
        'pages': pagination.pages,
        'total': pagination.total,
    })


@images_bp.route('/api/images/upload', methods=['POST'])
@login_required
def api_upload_images():
    files = request.files.getlist('files')
    if not files or files[0].filename == '':
        return jsonify({'error': '请选择要上传的图片'}), 400

    class_id = request.form.get('class_id', type=int)
    scene_id = request.form.get('scene_id', type=int)

    if not class_id:
        return jsonify({'error': '请选择班级'}), 400

    uploaded = []
    errors = []

    for f in files:
        if not allowed_file(f.filename):
            errors.append(f'{f.filename}: 不支持的文件格式')
            continue

        try:
            filename, relative_path, file_size, width, height = save_upload(f)
            image = Image(
                class_id=class_id,
                scene_id=scene_id,
                uploaded_by=current_user.id,
                filename=filename,
                original_filename=f.filename,
                file_path=relative_path,
                file_size=file_size,
                width=width,
                height=height,
                status='pending',
            )
            db.session.add(image)
            db.session.flush()
            uploaded.append({
                'id': image.id,
                'filename': f.filename,
                'file_path': relative_path.replace(os.sep, '/'),
            })
        except Exception as e:
            errors.append(f'{f.filename}: {str(e)}')

    db.session.commit()

    return jsonify({
        'uploaded': uploaded,
        'errors': errors,
        'message': f'成功上传 {len(uploaded)} 张图片'
    })


@images_bp.route('/api/images/<int:image_id>', methods=['GET'])
@login_required
def api_get_image(image_id):
    image = Image.query.get_or_404(image_id)
    analysis = image.analysis

    result = {
        'id': image.id,
        'class_id': image.class_id,
        'class_name': image.class_.name if image.class_ else None,
        'scene_id': image.scene_id,
        'scene_name': image.scene.name if image.scene else None,
        'original_filename': image.original_filename,
        'file_path': image.file_path.replace(os.sep, '/'),
        'file_size': image.file_size,
        'width': image.width,
        'height': image.height,
        'upload_time': image.upload_time.isoformat(),
        'status': image.status,
        'error_message': image.error_message,
    }

    if analysis:
        result['analysis'] = {
            'stress_index': analysis.stress_index,
            'warning_level': analysis.warning_level,
            'crowd_density_score': analysis.crowd_density_score,
            'activity_level_score': analysis.activity_level_score,
            'posture_score': analysis.posture_score,
            'behavioral_composite': analysis.behavioral_composite,
            'scene_type_score': analysis.scene_type_score,
            'lighting_score': analysis.lighting_score,
            'space_utilization_score': analysis.space_utilization_score,
            'environmental_composite': analysis.environmental_composite,
            'ocr_text': analysis.ocr_text,
            'stress_keywords_found': analysis.stress_keywords_found,
            'keyword_count': analysis.keyword_count,
            'text_stress_score': analysis.text_stress_score,
            'detected_scene_id': analysis.detected_scene_id,
            'analyzed_at': analysis.analyzed_at.isoformat() if analysis.analyzed_at else None,
        }

    return jsonify(result)


@images_bp.route('/api/images/<int:image_id>', methods=['DELETE'])
@login_required
def api_delete_image(image_id):
    image = Image.query.get_or_404(image_id)
    try:
        delete_upload(image.file_path)
    except Exception:
        pass
    db.session.delete(image)
    db.session.commit()
    return jsonify({'message': '已删除'})
