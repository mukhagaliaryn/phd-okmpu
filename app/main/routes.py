import io
from flask import render_template, request, Response, session, redirect, url_for
from app.main import bp
from app.models import Candidate, Supervisor


@bp.route('/lang/<code>')
def set_lang(code):
    if code in ('kz',):
        session['lang'] = code
    referrer = request.referrer
    if referrer and referrer.startswith(request.host_url):
        return redirect(referrer)
    return redirect(url_for('main.index'))


def _build_query():
    q = request.args.get('q', '').strip()
    program_filter  = request.args.get('program', '').strip()
    supervisor_filter = request.args.get('supervisor', '').strip()
    defended_filter = request.args.get('defended', '').strip()  # 'yes' | 'no' | ''

    from app.models import candidate_supervisors
    cq = Candidate.query

    if q:
        cq = cq.filter(Candidate.fio.ilike(f'%{q}%'))
    if program_filter:
        cq = cq.filter(Candidate.program == program_filter)
    if supervisor_filter:
        cq = cq.filter(Candidate.supervisors.any(
            Supervisor.full_name.ilike(f'%{supervisor_filter}%')
        ))
    if defended_filter == 'yes':
        cq = cq.filter(Candidate.is_defended == True)
    elif defended_filter == 'no':
        cq = cq.filter(Candidate.is_defended == False)

    return cq.order_by(Candidate.updated_at.desc())


@bp.route('/')
def index():
    q = request.args.get('q', '').strip()
    program_filter    = request.args.get('program', '').strip()
    supervisor_filter = request.args.get('supervisor', '').strip()
    defended_filter   = request.args.get('defended', '').strip()

    candidates = _build_query().all()

    programs = [r[0] for r in
                Candidate.query.with_entities(Candidate.program)
                .distinct().order_by(Candidate.program).all()]

    return render_template('main/index.html',
                           candidates=candidates,
                           programs=programs,
                           query=q,
                           program_filter=program_filter,
                           supervisor_filter=supervisor_filter,
                           defended_filter=defended_filter)


@bp.route('/export/excel')
def export_excel():
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    candidates = _build_query().all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Докторанттар'

    headers = [
        '№', 'Докторанттың аты-жөні', 'Білім беру бағдарламасы',
        'Тақырып (қазақша)', 'Тема (орысша)', 'Topic (English)',
        'Ғылыми жетекші', 'Ғылыми дәреже',
        'Бұйрық нөмірі', 'Бұйрық күні',
    ]
    col_widths = [5, 28, 28, 40, 40, 40, 25, 20, 18, 14]

    header_font = Font(name='Times New Roman', bold=True, size=11)
    header_fill = PatternFill('solid', fgColor='1B3A6B')
    header_font_white = Font(name='Times New Roman', bold=True, size=11, color='FFFFFF')
    cell_font = Font(name='Times New Roman', size=10)
    wrap = Alignment(wrap_text=True, vertical='top')
    thin = Side(style='thin', color='000000')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_idx, (header, width) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font_white
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = border
        ws.column_dimensions[cell.column_letter].width = width

    ws.row_dimensions[1].height = 35

    for row_idx, c in enumerate(candidates, 2):
        sup_names  = ', '.join(s.full_name for s in c.supervisors)
        sup_degrees = ', '.join(s.degree for s in c.supervisors if s.degree)

        row_data = [
            row_idx - 1,
            c.fio,
            c.program,
            c.topic_kz or '',
            c.topic_ru or '',
            c.topic_en or '',
            sup_names,
            sup_degrees,
            c.order_number or '',
            c.order_date or '',
        ]
        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.font = cell_font
            cell.alignment = wrap
            cell.border = border

        # Чередование строк
        if row_idx % 2 == 0:
            for col_idx in range(1, len(headers) + 1):
                ws.cell(row=row_idx, column=col_idx).fill = PatternFill('solid', fgColor='F4F7FC')

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return Response(
        output.read(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': 'attachment; filename="dissertations.xlsx"'}
    )
