from datetime import datetime, timezone

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField
from wtforms.validators import DataRequired, Length

from app import db, limiter
from app.models.user import User

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


# ── Formulários ────────────────────────────────────────────
class LoginForm(FlaskForm):
    username = StringField('Usuário', validators=[DataRequired(), Length(1, 64)])
    password = PasswordField('Senha',  validators=[DataRequired(), Length(1, 128)])
    remember = BooleanField('Lembrar de mim')


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Senha atual',   validators=[DataRequired()])
    new_password     = PasswordField('Nova senha',     validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField('Confirmar nova', validators=[DataRequired()])


class CreateTechnicianForm(FlaskForm):
    username  = StringField('Usuário',    validators=[DataRequired(), Length(3, 64)])
    full_name = StringField('Nome completo', validators=[DataRequired(), Length(3, 128)])
    password  = PasswordField('Senha',    validators=[DataRequired(), Length(min=8)])
    email     = StringField('E-mail (opcional)')
    phone     = StringField('Telefone (opcional)')


# ── Rotas ──────────────────────────────────────────────────
@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute")   # Brute-force protection
def login():
    if current_user.is_authenticated:
        return _redirect_by_role()

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip().lower()).first()

        if user and user.active and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            user.update_last_login()
            flash(f'Bem-vindo, {user.full_name}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or _redirect_by_role().location)
        else:
            flash('Usuário ou senha inválidos.', 'danger')

    return render_template('auth/login.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Você saiu com segurança.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/trocar-senha', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash('Senha atual incorreta.', 'danger')
        elif form.new_password.data != form.confirm_password.data:
            flash('Nova senha e confirmação não coincidem.', 'danger')
        elif len(form.new_password.data) < 8:
            flash('A nova senha deve ter pelo menos 8 caracteres.', 'warning')
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash('Senha alterada com sucesso!', 'success')
            return redirect(_redirect_by_role().location)

    return render_template('auth/change_password.html', form=form)


@auth_bp.route('/criar-tecnico', methods=['GET', 'POST'])
@login_required
def create_technician():
    """Apenas admins podem criar novos técnicos."""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('tech.dashboard'))

    form = CreateTechnicianForm()
    if form.validate_on_submit():
        username = form.username.data.strip().lower()
        if User.query.filter_by(username=username).first():
            flash('Nome de usuário já existe.', 'danger')
        else:
            tech = User(
                username=username,
                full_name=form.full_name.data.strip(),
                email=form.email.data.strip() or None,
                phone=form.phone.data.strip() or None,
                role='technician',
                active=True,
            )
            tech.set_password(form.password.data)
            db.session.add(tech)
            db.session.commit()
            flash(f'Técnico "{tech.full_name}" criado com sucesso!', 'success')
            return redirect(url_for('tech.dashboard'))

    return render_template('auth/create_technician.html', form=form)


# ── Helpers ────────────────────────────────────────────────
def _redirect_by_role():
    if current_user.is_technician():
        return redirect(url_for('tech.dashboard'))
    return redirect(url_for('client.index'))
