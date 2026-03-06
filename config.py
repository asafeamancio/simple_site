import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    # ── Segurança ──────────────────────────────────────────────
    # OBRIGATÓRIO: gere com → python setup_keys.py
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-INSEGURO-troque-antes-de-subir'
    ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY')

    # ── Banco de dados ─────────────────────────────────────────
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }

    # ── CSRF ───────────────────────────────────────────────────
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # ── Sessão ─────────────────────────────────────────────────
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # ── Dados da loja (usados nos PDFs) ────────────────────────
    STORE_NAME    = os.environ.get('STORE_NAME',    'TechFix Assistência Técnica')
    STORE_PHONE   = os.environ.get('STORE_PHONE',   '(11) 99999-9999')
    STORE_ADDRESS = os.environ.get('STORE_ADDRESS', 'Endereço da Loja')
    STORE_CNPJ    = os.environ.get('STORE_CNPJ',    '00.000.000/0001-00')


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get('DATABASE_URL') or
        'sqlite:///assistencia_dev.db'
    )
    SESSION_COOKIE_SECURE = False   # localhost não tem HTTPS


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False

    # Em produção: defina DATABASE_URL no painel da hospedagem
    # PostgreSQL (Render/Railway): postgresql://user:pass@host/db
    # SQLite simples:              sqlite:///assistencia.db
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get('DATABASE_URL') or
        'sqlite:///assistencia.db'
    )

    @classmethod
    def init_app(cls, app):
        # Fix para URLs postgres do Render (começam com "postgres://")
        db_url = app.config.get('SQLALCHEMY_DATABASE_URI', '')
        if db_url.startswith('postgres://'):
            app.config['SQLALCHEMY_DATABASE_URI'] = db_url.replace(
                'postgres://', 'postgresql://', 1
            )

    SESSION_COOKIE_SECURE = True
    WTF_CSRF_SSL_STRICT   = True


config = {
    'development': DevelopmentConfig,
    'production':  ProductionConfig,
    'default':     DevelopmentConfig,
}
