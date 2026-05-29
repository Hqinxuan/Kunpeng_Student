from datetime import date, timedelta
from flask import Blueprint, jsonify, request, send_file, make_response
from flask_login import login_required
from io import BytesIO
from app import db
from app.models import StressRecord, Class, ImageAnalysis, Image
from app.utils.stats import determine_warning_level

export_bp = Blueprint('export', __name__, url_prefix='/api')


@export_bp.route('/export/stress-data', methods=['GET'])
@login_required
def export_stress_data():
    class_id = request.args.get('class_id', type=int)
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    fmt = request.args.get('format', 'xlsx')

    query = StressRecord.query

    if class_id:
        query = query.filter_by(class_id=class_id)
    if date_from:
        query = query.filter(StressRecord.record_date >= __import__('datetime').datetime.strptime(date_from, '%Y-%m-%d').date())
    if date_to:
        query = query.filter(StressRecord.record_date <= __import__('datetime').datetime.strptime(date_to, '%Y-%m-%d').date())
    if not date_from and not date_to:
        query = query.filter(StressRecord.record_date >= date.today() - timedelta(days=30))

    records = query.order_by(StressRecord.record_date.desc()).all()

    if fmt == 'csv':
        lines = ['日期,班级,平均压力指数,最低指数,最高指数,样本数,预警等级']
        for r in records:
            class_name = r.class_.name if r.class_ else '未知'
            lines.append(f'{r.record_date},{class_name},{r.avg_stress_index},{r.min_stress_index},{r.max_stress_index},{r.sample_count},{r.warning_level}')
        content = '\n'.join(lines)
        response = make_response(content)
        response.headers['Content-Type'] = 'text/csv; charset=utf-8'
        response.headers['Content-Disposition'] = 'attachment; filename=stress_data.csv'
        return response

    # Default: Excel format
    try:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = '压力数据'
        ws.append(['日期', '班级', '平均压力指数', '最低指数', '最高指数', '样本数', '预警等级'])

        for r in records:
            class_name = r.class_.name if r.class_ else '未知'
            ws.append([
                r.record_date.isoformat(),
                class_name,
                r.avg_stress_index,
                r.min_stress_index,
                r.max_stress_index,
                r.sample_count,
                r.warning_level,
            ])

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='stress_data.xlsx'
        )
    except ImportError:
        return jsonify({'error': 'openpyxl 未安装，无法导出 Excel'}), 500
