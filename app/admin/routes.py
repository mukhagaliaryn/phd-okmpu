from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.admin import bp
from app.admin.forms import UserCreateForm, UserEditForm, ResetPasswordForm, ProgramForm, SupervisorForm
from app.models import User, Candidate, ChangeLog, Program, Supervisor
from app.decorators import admin_required, operator_required


@bp.route('/')
@login_required
@admin_required
def index():
    return redirect(url_for('admin.users'))


@bp.route('/users')
@login_required
@admin_required
def users():
    all_users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users)


@bp.route('/users/new', methods=['GET', 'POST'])
@login_required
@admin_required
def user_new():
    form = UserCreateForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data.strip()).first():
            flash('Бұл логинмен пайдаланушы бұрыннан бар.', 'danger')
            return render_template('admin/user_form.html', form=form, title='Жаңа пайдаланушы')
        user = User(
            username=form.username.data.strip(),
            full_name=form.full_name.data.strip(),
            role=form.role.data,
            is_active=True,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash(f'«{user.username}» пайдаланушысы жасалды.', 'success')
        return redirect(url_for('admin.users'))
    return render_template('admin/user_form.html', form=form, title='Жаңа пайдаланушы')


@bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def user_edit(user_id):
    user = db.get_or_404(User, user_id)
    form = UserEditForm(obj=user)
    if form.validate_on_submit():
        user.full_name = form.full_name.data.strip()
        user.role = form.role.data
        user.is_active = form.is_active.data
        db.session.commit()
        flash('Пайдаланушы деректері жаңартылды.', 'success')
        return redirect(url_for('admin.users'))
    return render_template('admin/user_form.html', form=form, title='Пайдаланушыны өңдеу',
                           user=user)


@bp.route('/users/<int:user_id>/reset-password', methods=['GET', 'POST'])
@login_required
@admin_required
def user_reset_password(user_id):
    user = db.get_or_404(User, user_id)
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash(f'«{user.username}» пайдаланушысының құпия сөзі өзгертілді.', 'success')
        return redirect(url_for('admin.users'))
    return render_template('admin/user_form.html', form=form, title='Құпия сөзді қалпына келтіру', user=user)


@bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@login_required
@admin_required
def user_toggle(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash('Өз тіркелгіңізді бұғаттауға болмайды.', 'danger')
        return redirect(url_for('admin.users'))
    user.is_active = not user.is_active
    db.session.commit()
    state = 'бұғаты алынды' if user.is_active else 'бұғатталды'
    flash(f'«{user.username}» пайдаланушысы {state}.', 'success')
    return redirect(url_for('admin.users'))


@bp.route('/programs')
@login_required
@operator_required
def programs():
    all_programs = Program.query.order_by(Program.code).all()
    return render_template('admin/programs.html', programs=all_programs)


@bp.route('/programs/new', methods=['GET', 'POST'])
@login_required
@operator_required
def program_new():
    form = ProgramForm()
    if form.validate_on_submit():
        code = form.code.data.strip()
        title = form.title.data.strip()
        if Program.query.filter_by(code=code).first():
            flash(f'«{code}» шифрымен бағдарлама бұрыннан бар.', 'danger')
        else:
            prog = Program(code=code, title=title, is_active=form.is_active.data)
            db.session.add(prog)
            db.session.commit()
            flash(f'«{prog.full_name}» бағдарламасы қосылды.', 'success')
            return redirect(url_for('admin.programs'))
    return render_template('admin/program_form.html', form=form,
                           title='Бағдарлама қосу')


@bp.route('/programs/<int:prog_id>/edit', methods=['GET', 'POST'])
@login_required
@operator_required
def program_edit(prog_id):
    prog = db.get_or_404(Program, prog_id)
    form = ProgramForm(obj=prog)
    if form.validate_on_submit():
        dup = Program.query.filter(
            Program.code == form.code.data.strip(),
            Program.id != prog.id
        ).first()
        if dup:
            flash(f'«{form.code.data.strip()}» шифрымен бағдарлама бұрыннан бар.', 'danger')
        else:
            prog.code = form.code.data.strip()
            prog.title = form.title.data.strip()
            prog.is_active = form.is_active.data
            db.session.commit()
            flash('Бағдарлама жаңартылды.', 'success')
            return redirect(url_for('admin.programs'))
    return render_template('admin/program_form.html', form=form,
                           title='Бағдарламаны өңдеу', prog=prog)


@bp.route('/programs/<int:prog_id>/toggle', methods=['POST'])
@login_required
@operator_required
def program_toggle(prog_id):
    prog = db.get_or_404(Program, prog_id)
    prog.is_active = not prog.is_active
    db.session.commit()
    state = 'белсендірілді' if prog.is_active else 'тізімнен жасырылды'
    flash(f'«{prog.full_name}» бағдарламасы {state}.', 'success')
    return redirect(url_for('admin.programs'))


@bp.route('/programs/<int:prog_id>/delete', methods=['POST'])
@login_required
@operator_required
def program_delete(prog_id):
    prog = db.get_or_404(Program, prog_id)
    count = Candidate.query.filter_by(program=prog.full_name).count()
    if count:
        flash(f'Жою мүмкін емес: бағдарлама {count} жазбада қолданылады.', 'danger')
        return redirect(url_for('admin.programs'))
    db.session.delete(prog)
    db.session.commit()
    flash('Бағдарлама жойылды.', 'success')
    return redirect(url_for('admin.programs'))


@bp.route('/supervisors')
@login_required
@operator_required
def supervisors():
    all_supervisors = Supervisor.query.order_by(Supervisor.full_name).all()
    return render_template('admin/supervisors.html', supervisors=all_supervisors)


@bp.route('/supervisors/new', methods=['GET', 'POST'])
@login_required
@operator_required
def supervisor_new():
    form = SupervisorForm()
    if form.validate_on_submit():
        sup = Supervisor(
            full_name=form.full_name.data.strip(),
            degree=(form.degree.data or '').strip() or None,
            orcid=(form.orcid.data or '').strip() or None,
            scopus=(form.scopus.data or '').strip() or None,
            wos=(form.wos.data or '').strip() or None,
            scholar=(form.scholar.data or '').strip() or None,
            is_active=form.is_active.data,
        )
        db.session.add(sup)
        db.session.commit()
        flash(f'«{sup.full_name}» жетекшісі қосылды.', 'success')
        return redirect(url_for('admin.supervisors'))
    return render_template('admin/supervisor_form.html', form=form,
                           title='Жетекші қосу')


@bp.route('/supervisors/<int:sup_id>/edit', methods=['GET', 'POST'])
@login_required
@operator_required
def supervisor_edit(sup_id):
    sup = db.get_or_404(Supervisor, sup_id)
    form = SupervisorForm(obj=sup)
    if form.validate_on_submit():
        sup.full_name = form.full_name.data.strip()
        sup.degree = (form.degree.data or '').strip() or None
        sup.orcid = (form.orcid.data or '').strip() or None
        sup.scopus = (form.scopus.data or '').strip() or None
        sup.wos = (form.wos.data or '').strip() or None
        sup.scholar = (form.scholar.data or '').strip() or None
        sup.is_active = form.is_active.data
        db.session.commit()
        flash('Жетекші деректері жаңартылды.', 'success')
        return redirect(url_for('admin.supervisors'))
    return render_template('admin/supervisor_form.html', form=form,
                           title='Жетекшіні өңдеу', sup=sup)


@bp.route('/supervisors/<int:sup_id>/toggle', methods=['POST'])
@login_required
@operator_required
def supervisor_toggle(sup_id):
    sup = db.get_or_404(Supervisor, sup_id)
    sup.is_active = not sup.is_active
    db.session.commit()
    state = 'белсендірілді' if sup.is_active else 'тізімнен жасырылды'
    flash(f'«{sup.full_name}» жетекшісі {state}.', 'success')
    return redirect(url_for('admin.supervisors'))


@bp.route('/supervisors/<int:sup_id>/delete', methods=['POST'])
@login_required
@operator_required
def supervisor_delete(sup_id):
    sup = db.get_or_404(Supervisor, sup_id)
    count = sup.candidates.count()
    if count:
        flash(f'Жою мүмкін емес: жетекші {count} докторантпен байланысты.', 'danger')
        return redirect(url_for('admin.supervisors'))
    db.session.delete(sup)
    db.session.commit()
    flash('Жетекші жойылды.', 'success')
    return redirect(url_for('admin.supervisors'))


@bp.route('/audit')
@login_required
@admin_required
def audit():
    user_filter = request.args.get('user', '').strip()
    candidate_filter = request.args.get('candidate', '').strip()

    logs_q = ChangeLog.query.join(Candidate)

    if user_filter:
        logs_q = logs_q.filter(ChangeLog.changed_by == user_filter)
    if candidate_filter:
        try:
            cid = int(candidate_filter)
            logs_q = logs_q.filter(ChangeLog.candidate_id == cid)
        except ValueError:
            pass

    logs = logs_q.order_by(ChangeLog.timestamp.desc()).all()

    all_users = [r[0] for r in
                 ChangeLog.query.with_entities(ChangeLog.changed_by).distinct().order_by(ChangeLog.changed_by).all()]
    all_candidates = Candidate.query.order_by(Candidate.fio).all()

    return render_template('admin/audit.html',
                           logs=logs,
                           all_users=all_users,
                           all_candidates=all_candidates,
                           user_filter=user_filter,
                           candidate_filter=candidate_filter)
