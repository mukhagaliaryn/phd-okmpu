from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.auth import bp
from app.auth.forms import LoginForm
from app.models import User


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()
        if user is None or not user.check_password(form.password.data):
            flash('Логин немесе құпия сөз қате.', 'danger')
            return render_template('auth/login.html', form=form)
        if not user.is_active:
            flash('Тіркелгі бұғатталған. Әкімшіге хабарласыңыз.', 'danger')
            return render_template('auth/login.html', form=form)
        login_user(user)
        next_page = request.args.get('next')
        if next_page and next_page.startswith('/'):
            return redirect(next_page)
        return redirect(url_for('main.index'))
    return render_template('auth/login.html', form=form)


@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Жүйеден шықтыңыз.', 'info')
    return redirect(url_for('main.index'))
