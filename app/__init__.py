from flask import Flask, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from config import config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
# storage_uri="memory://" elimina o aviso de desenvolvimento
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://",
)


def create_app(config_name='default'):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config[config_name])

    # Inicializa extensões
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # Configurações do login
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Faça login para acessar esta página.'
    login_manager.login_message_category = 'warning'
    login_manager.session_protection = 'strong'

    # Registra blueprints
    from app.routes.auth import auth_bp
    from app.routes.technician import tech_bp
    from app.routes.client import client_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tech_bp, url_prefix='/tecnico')
    app.register_blueprint(client_bp, url_prefix='/cliente')

    # ── Rotas raiz ────────────────────────────────────────────
    @app.route('/')
    def index():
        """Página inicial: redireciona para área do cliente."""
        return redirect(url_for('client.index'))

    @app.route('/tecnico-login')
    def tecnico_login_redirect():
        """Atalho amigável para o login do técnico."""
        return redirect(url_for('auth.login'))

    # Rota de atalho: /=OS-2024-0001 → página da OS (fácil de enviar no WhatsApp)
    @app.route('/=<os_number>')
    def os_shortcut(os_number):
        return redirect(url_for('client.os_detail', os_number=os_number))

    # ── Páginas de erro personalizadas ────────────────────────
    @app.errorhandler(403)
    def forbidden(e):
        return _error_page(403, 'Acesso negado',
                           'Você não tem permissão para acessar esta página.')

    @app.errorhandler(404)
    def not_found(e):
        return _error_page(404, 'Página não encontrada',
                           'O endereço acessado não existe.')

    @app.errorhandler(429)
    def too_many_requests(e):
        return _error_page(429, 'Muitas tentativas',
                           'Aguarde alguns minutos antes de tentar novamente.')

    @app.errorhandler(500)
    def server_error(e):
        return _error_page(500, 'Erro interno',
                           'Ocorreu um erro. Tente novamente em instantes.')

    # Cria tabelas se não existirem
    with app.app_context():
        db.create_all()
        _create_default_admin(app)

    return app


def _error_page(code: int, title: str, message: str):
    from flask import render_template_string
    html = f"""
    {{% extends 'base.html' %}}
    {{% block title %}}{code} — {title}{{% endblock %}}
    {{% block content %}}
    <div class="row justify-content-center mt-5">
      <div class="col-12 col-md-5 text-center">
        <div style="font-size:5rem;font-weight:900;color:#dee2e6">{code}</div>
        <h4 class="fw-bold">{title}</h4>
        <p class="text-muted">{message}</p>
        <a href="/" class="btn btn-primary mt-2">
          <i class="bi bi-house me-1"></i>Voltar ao início
        </a>
      </div>
    </div>
    {{% endblock %}}
    """
    return render_template_string(html), code


def _create_default_admin(app):
    """Cria o técnico administrador padrão se não existir nenhum usuário."""
    from app.models.user import User
    import os

    if User.query.count() == 0:
        admin = User(
            username='admin',
            full_name='Administrador',
            role='technician',
            active=True,
        )
        admin.set_password('admin123')  # TROCAR IMEDIATAMENTE após primeiro login
        db.session.add(admin)
        db.session.commit()
        print("\n" + "="*60)
        print("  USUÁRIO PADRÃO CRIADO:")
        print("  Usuário: admin")
        print("  Senha:   admin123")
        print("  ⚠️  TROQUE A SENHA IMEDIATAMENTE!")
        print("="*60 + "\n")
