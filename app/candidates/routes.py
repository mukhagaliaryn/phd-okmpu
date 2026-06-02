from datetime import datetime, timezone
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.candidates import bp
from app.candidates.forms import CandidateForm
from app.models import Candidate, ChangeLog, Program, Supervisor
from app.decorators import operator_required, admin_required

TRACKED_FIELDS = ('fio', 'program', 'topic_kz', 'topic_ru', 'topic_en',
                  'order_number', 'order_date')


def _log(candidate_id, field, old_value, new_value, action, username):
    db.session.add(ChangeLog(
        candidate_id=candidate_id,
        field=field,
        old_value=str(old_value) if old_value is not None else None,
        new_value=str(new_value) if new_value is not None else None,
        changed_by=username,
        action=action,
        timestamp=datetime.now(timezone.utc),
    ))


def _supervisor_choices():
    sups = Supervisor.query.filter_by(is_active=True).order_by(Supervisor.full_name).all()
    return [(s.id, s.display_name) for s in sups]


def _populate_form(form):
    form.program.choices = [('', '— Бағдарламаны таңдаңыз —')] + \
                           [(p.full_name, p.full_name)
                            for p in Program.query.filter_by(is_active=True)
                                                   .order_by(Program.code).all()]
    form.supervisor_ids.choices = _supervisor_choices()


@bp.route('/<int:candidate_id>')
def detail(candidate_id):
    candidate = db.get_or_404(Candidate, candidate_id)

    action_filter = request.args.get('action', '').strip()
    field_filter  = request.args.get('field', '').strip()
    user_filter   = request.args.get('user', '').strip()

    logs_q = candidate.changelog
    if action_filter:
        logs_q = logs_q.filter(ChangeLog.action == action_filter)
    if field_filter:
        logs_q = logs_q.filter(ChangeLog.field == field_filter)
    if user_filter:
        logs_q = logs_q.filter(ChangeLog.changed_by == user_filter)
    logs = logs_q.order_by(ChangeLog.timestamp.desc()).all()

    all_users = [r[0] for r in
                 candidate.changelog.with_entities(ChangeLog.changed_by)
                 .distinct().order_by(ChangeLog.changed_by).all()]

    return render_template('candidates/detail.html',
                           candidate=candidate, logs=logs,
                           all_users=all_users,
                           action_filter=action_filter,
                           field_filter=field_filter,
                           user_filter=user_filter)


@bp.route('/new', methods=['GET', 'POST'])
@login_required
@operator_required
def new():
    form = CandidateForm()
    _populate_form(form)

    if form.validate_on_submit():
        selected_sups = Supervisor.query.filter(
            Supervisor.id.in_(form.supervisor_ids.data or [])
        ).all()

        candidate = Candidate(
            fio=form.fio.data.strip(),
            program=form.program.data,
            topic_kz=(form.topic_kz.data or '').strip() or None,
            topic_ru=(form.topic_ru.data or '').strip() or None,
            topic_en=(form.topic_en.data or '').strip() or None,
            order_number=(form.order_number.data or '').strip() or None,
            order_date=(form.order_date.data or '').strip() or None,
        )
        candidate.supervisors = selected_sups
        now = datetime.now(timezone.utc)
        candidate.created_at = now
        candidate.updated_at = now
        db.session.add(candidate)
        db.session.flush()

        for field in TRACKED_FIELDS:
            val = getattr(candidate, field)
            if val is not None:
                _log(candidate.id, field, None, val, 'create', current_user.username)

        if selected_sups:
            sup_names = ', '.join(s.full_name for s in selected_sups)
            _log(candidate.id, 'supervisors', None, sup_names, 'create', current_user.username)

        db.session.commit()
        flash('Докторант қосылды.', 'success')
        return redirect(url_for('candidates.detail', candidate_id=candidate.id))

    no_programs = not Program.query.filter_by(is_active=True).first()
    no_supervisors = not Supervisor.query.filter_by(is_active=True).first()
    return render_template('candidates/form.html', form=form,
                           title='Докторант қосу',
                           no_programs=no_programs,
                           no_supervisors=no_supervisors)


@bp.route('/<int:candidate_id>/edit', methods=['GET', 'POST'])
@login_required
@operator_required
def edit(candidate_id):
    candidate = db.get_or_404(Candidate, candidate_id)
    form = CandidateForm(obj=candidate)
    _populate_form(form)

    # Если текущей программы нет в списке — добавляем как опцию
    known_progs = [c[0] for c in form.program.choices]
    if candidate.program and candidate.program not in known_progs:
        form.program.choices.append((candidate.program, f'{candidate.program} (ескірген)'))

    if request.method == 'GET':
        form.supervisor_ids.data = [s.id for s in candidate.supervisors]

    if form.validate_on_submit():
        new_sup_ids = set(form.supervisor_ids.data or [])
        old_sup_ids = {s.id for s in candidate.supervisors}

        new_vals = {
            'fio': form.fio.data.strip(),
            'program': form.program.data,
            'topic_kz': (form.topic_kz.data or '').strip() or None,
            'topic_ru': (form.topic_ru.data or '').strip() or None,
            'topic_en': (form.topic_en.data or '').strip() or None,
            'order_number': (form.order_number.data or '').strip() or None,
            'order_date': (form.order_date.data or '').strip() or None,
        }
        changed = False

        for field, new_val in new_vals.items():
            old_val = getattr(candidate, field)
            if old_val != new_val:
                _log(candidate.id, field, old_val, new_val, 'update', current_user.username)
                setattr(candidate, field, new_val)
                changed = True

        # Отслеживаем изменения жетекшей
        if new_sup_ids != old_sup_ids:
            new_sups = Supervisor.query.filter(Supervisor.id.in_(new_sup_ids)).all()
            old_sups = candidate.supervisors
            old_names = ', '.join(s.full_name for s in old_sups) or '—'
            new_names = ', '.join(s.full_name for s in new_sups) or '—'
            _log(candidate.id, 'supervisors', old_names, new_names, 'update', current_user.username)
            candidate.supervisors = new_sups
            changed = True

        if changed:
            candidate.updated_at = datetime.now(timezone.utc)
            db.session.commit()
            flash('Деректер жаңартылды.', 'success')
        else:
            flash('Өзгерістер анықталмады.', 'info')
        return redirect(url_for('candidates.detail', candidate_id=candidate.id))

    no_programs = not Program.query.filter_by(is_active=True).first()
    no_supervisors = not Supervisor.query.filter_by(is_active=True).first()
    return render_template('candidates/form.html', form=form,
                           title='Докторантты өңдеу',
                           candidate=candidate,
                           no_programs=no_programs,
                           no_supervisors=no_supervisors)


@bp.route('/<int:candidate_id>/toggle-defended', methods=['POST'])
@login_required
@operator_required
def toggle_defended(candidate_id):
    candidate = db.get_or_404(Candidate, candidate_id)
    old_val = candidate.is_defended
    candidate.is_defended = not candidate.is_defended
    candidate.defended_at = datetime.now(timezone.utc) if candidate.is_defended else None
    candidate.updated_at = datetime.now(timezone.utc)
    _log(candidate.id, 'is_defended',
         'Қорғаған' if old_val else 'Қорғамаған',
         'Қорғаған' if candidate.is_defended else 'Қорғамаған',
         'update', current_user.username)
    db.session.commit()
    if candidate.is_defended:
        flash(f'{candidate.fio} қорғаған деп белгіленді.', 'success')
    else:
        flash('Қорғау белгісі алынып тасталды.', 'info')
    return redirect(url_for('candidates.detail', candidate_id=candidate.id))


@bp.route('/<int:candidate_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(candidate_id):
    candidate = db.get_or_404(Candidate, candidate_id)
    db.session.delete(candidate)
    db.session.commit()
    flash('Жазба жойылды.', 'success')
    return redirect(url_for('main.index'))
