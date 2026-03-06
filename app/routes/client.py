from flask import Blueprint, render_template, request, flash
from flask_wtf import FlaskForm
from wtforms import StringField
from wtforms.validators import DataRequired, Length

from app.models.service_order import ServiceOrder

client_bp = Blueprint('client', __name__)


class SearchForm(FlaskForm):
    query = StringField(
        'Buscar por nome, CPF, telefone ou número da OS',
        validators=[DataRequired(), Length(min=3, max=128)]
    )


@client_bp.route('/', methods=['GET', 'POST'])
def index():
    form = SearchForm()
    results = None

    if form.validate_on_submit():
        results = ServiceOrder.search_by_client(form.query.data)
        if not results:
            flash('Nenhuma ordem de serviço encontrada com esses dados.', 'warning')

    return render_template('client/index.html', form=form, results=results)


@client_bp.route('/os/<os_number>')
def os_detail(os_number):
    """Página pública de acompanhamento — mostra apenas info não sensível."""
    os = ServiceOrder.query.filter_by(os_number=os_number).first_or_404()
    return render_template('client/os_detail.html', os=os,
                           STATUS_LABELS=ServiceOrder.STATUS_LABELS)
