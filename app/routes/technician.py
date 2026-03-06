from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, send_file, current_app, abort)
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import (StringField, TextAreaField, SelectField,
                     DecimalField, IntegerField)
from wtforms.validators import DataRequired, Length, Optional, NumberRange

from app import db
from app.models.service_order import ServiceOrder
from app.utils.pdf_generator import generate_receipt_pdf, generate_warranty_pdf

tech_bp = Blueprint('tech', __name__)


# ── Formulários ────────────────────────────────────────────
class ServiceOrderForm(FlaskForm):
    # Cliente
    client_name  = StringField('Nome do cliente',  validators=[DataRequired(), Length(2, 128)])
    client_cpf   = StringField('CPF',               validators=[Optional(), Length(max=14)])
    client_phone = StringField('Telefone/WhatsApp', validators=[DataRequired(), Length(8, 20)])
    client_email = StringField('E-mail',            validators=[Optional(), Length(max=128)])

    # Aparelho
    device_brand   = StringField('Marca',   validators=[Optional(), Length(max=64)])
    device_model   = StringField('Modelo',  validators=[DataRequired(), Length(1, 128)])
    device_color   = StringField('Cor',     validators=[Optional(), Length(max=64)])
    device_imei    = StringField('IMEI',    validators=[Optional(), Length(max=20)])
    device_password = StringField('Senha do aparelho', validators=[Optional(), Length(max=64)])

    # Serviço
    issue_description = TextAreaField('Problema relatado', validators=[DataRequired(), Length(min=5)])
    budget            = DecimalField('Orçamento (R$)', validators=[Optional()], places=2)

    # Status (apenas edição)
    status = SelectField('Status', choices=list(ServiceOrder.STATUS_LABELS.items()),
                         coerce=str, default='received')


class EditServiceOrderForm(ServiceOrderForm):
    technician_notes = TextAreaField('Observações ao cliente', validators=[Optional()])
    internal_notes   = TextAreaField('Notas internas (só técnico vê)', validators=[Optional()])
    final_price      = DecimalField('Valor final cobrado (R$)', validators=[Optional()], places=2)
    warranty_days    = IntegerField('Dias de garantia', validators=[Optional(), NumberRange(min=0, max=3650)], default=90)


# ── Decorator de autorização ───────────────────────────────
def technician_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_technician():
            abort(403)
        return f(*args, **kwargs)
    return login_required(decorated)


# ── Rotas ──────────────────────────────────────────────────
@tech_bp.route('/')
@technician_required
def dashboard():
    status_filter = request.args.get('status', '')
    search = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)

    query = ServiceOrder.query

    if search:
        query = query.filter(
            db.or_(
                ServiceOrder.os_number.ilike(f'%{search}%'),
                ServiceOrder.client_name.ilike(f'%{search}%'),
                ServiceOrder.client_phone.ilike(f'%{search}%'),
                ServiceOrder.client_cpf.ilike(f'%{search}%'),
            )
        )
    if status_filter and status_filter in ServiceOrder.STATUS_LABELS:
        query = query.filter_by(status=status_filter)

    orders = query.order_by(ServiceOrder.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )

    # Contagens por status para o painel
    counts = {
        status: ServiceOrder.query.filter_by(status=status).count()
        for status in ServiceOrder.STATUS_LABELS
    }

    return render_template('technician/dashboard.html',
                           orders=orders,
                           counts=counts,
                           status_filter=status_filter,
                           search=search,
                           STATUS_LABELS=ServiceOrder.STATUS_LABELS)


@tech_bp.route('/nova-os', methods=['GET', 'POST'])
@technician_required
def create_os():
    form = ServiceOrderForm()
    # Remove status do form de criação
    del form.status

    if form.validate_on_submit():
        os_number = ServiceOrder.generate_os_number()
        os = ServiceOrder(
            os_number=os_number,
            client_name=form.client_name.data.strip(),
            client_cpf=(form.client_cpf.data or '').strip() or None,
            client_phone=form.client_phone.data.strip(),
            client_email=(form.client_email.data or '').strip() or None,
            device_brand=(form.device_brand.data or '').strip() or None,
            device_model=form.device_model.data.strip(),
            device_color=(form.device_color.data or '').strip() or None,
            device_imei=(form.device_imei.data or '').strip() or None,
            issue_description=form.issue_description.data.strip(),
            budget=form.budget.data,
            status='received',
            technician_id=current_user.id,
        )
        # Criptografa senha do aparelho
        os.device_password = form.device_password.data

        db.session.add(os)
        db.session.commit()

        flash(f'OS {os_number} criada com sucesso!', 'success')
        return redirect(url_for('tech.os_detail', os_number=os_number))

    return render_template('technician/create_os.html', form=form)


@tech_bp.route('/os/<os_number>')
@technician_required
def os_detail(os_number):
    os = ServiceOrder.query.filter_by(os_number=os_number).first_or_404()
    return render_template('technician/os_detail.html', os=os,
                           STATUS_LABELS=ServiceOrder.STATUS_LABELS)


@tech_bp.route('/os/<os_number>/editar', methods=['GET', 'POST'])
@technician_required
def edit_os(os_number):
    os = ServiceOrder.query.filter_by(os_number=os_number).first_or_404()
    form = EditServiceOrderForm(obj=os)

    if request.method == 'GET':
        # Carrega a senha descriptografada no form
        form.device_password.data = os.device_password
        form.status.data = os.status

    if form.validate_on_submit():
        os.client_name      = form.client_name.data.strip()
        os.client_cpf       = (form.client_cpf.data or '').strip() or None
        os.client_phone     = form.client_phone.data.strip()
        os.client_email     = (form.client_email.data or '').strip() or None
        os.device_brand     = (form.device_brand.data or '').strip() or None
        os.device_model     = form.device_model.data.strip()
        os.device_color     = (form.device_color.data or '').strip() or None
        os.device_imei      = (form.device_imei.data or '').strip() or None
        os.issue_description = form.issue_description.data.strip()
        os.budget           = form.budget.data
        os.final_price      = form.final_price.data
        os.status           = form.status.data
        os.technician_notes = (form.technician_notes.data or '').strip() or None
        os.internal_notes   = (form.internal_notes.data or '').strip() or None
        os.warranty_days    = form.warranty_days.data or 90
        os.device_password  = form.device_password.data  # re-criptografa

        from datetime import datetime, timezone
        if os.status == 'delivered' and not os.delivered_at:
            os.delivered_at = datetime.now(timezone.utc)

        db.session.commit()
        flash('OS atualizada com sucesso!', 'success')
        return redirect(url_for('tech.os_detail', os_number=os_number))

    return render_template('technician/edit_os.html', form=form, os=os,
                           STATUS_LABELS=ServiceOrder.STATUS_LABELS)


@tech_bp.route('/os/<os_number>/imprimir-canhoto')
@technician_required
def print_receipt(os_number):
    os = ServiceOrder.query.filter_by(os_number=os_number).first_or_404()
    store_info = {
        'name':    current_app.config['STORE_NAME'],
        'phone':   current_app.config['STORE_PHONE'],
        'address': current_app.config['STORE_ADDRESS'],
        'cnpj':    current_app.config['STORE_CNPJ'],
    }
    pdf_buffer = generate_receipt_pdf(os, store_info)
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        download_name=f'canhoto-{os_number}.pdf',
        as_attachment=False,
    )


@tech_bp.route('/os/<os_number>/imprimir-garantia')
@technician_required
def print_warranty(os_number):
    os = ServiceOrder.query.filter_by(os_number=os_number).first_or_404()
    if os.status not in ('ready', 'delivered'):
        flash('A garantia só pode ser gerada quando o aparelho estiver pronto ou entregue.', 'warning')
        return redirect(url_for('tech.os_detail', os_number=os_number))
    store_info = {
        'name':    current_app.config['STORE_NAME'],
        'phone':   current_app.config['STORE_PHONE'],
        'address': current_app.config['STORE_ADDRESS'],
        'cnpj':    current_app.config['STORE_CNPJ'],
    }
    pdf_buffer = generate_warranty_pdf(os, store_info)
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        download_name=f'garantia-{os_number}.pdf',
        as_attachment=False,
    )
