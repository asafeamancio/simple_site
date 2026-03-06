from datetime import datetime, timezone
from app import db
from app.utils.crypto import encrypt_value, decrypt_value


class ServiceOrder(db.Model):
    __tablename__ = 'service_orders'

    id = db.Column(db.Integer, primary_key=True)
    os_number = db.Column(db.String(20), unique=True, nullable=False, index=True)

    # --- Dados do cliente ---
    client_name = db.Column(db.String(128), nullable=False)
    client_cpf = db.Column(db.String(14), nullable=True, index=True)
    client_phone = db.Column(db.String(20), nullable=False)
    client_email = db.Column(db.String(128), nullable=True)

    # --- Dados do aparelho ---
    device_brand = db.Column(db.String(64), nullable=True)
    device_model = db.Column(db.String(128), nullable=False)
    device_color = db.Column(db.String(64), nullable=True)
    device_imei = db.Column(db.String(20), nullable=True)
    # Senha do aparelho criptografada (Fernet) — nunca em texto puro
    _device_password = db.Column('device_password', db.Text, nullable=True)

    # --- Serviço ---
    issue_description = db.Column(db.Text, nullable=False)
    budget = db.Column(db.Numeric(10, 2), nullable=True)
    final_price = db.Column(db.Numeric(10, 2), nullable=True)
    status = db.Column(db.String(32), nullable=False, default='received', index=True)
    warranty_days = db.Column(db.Integer, default=90)

    # --- Observações (visível ao cliente) ---
    technician_notes = db.Column(db.Text, nullable=True)

    # --- Notas internas (apenas técnico vê) ---
    internal_notes = db.Column(db.Text, nullable=True)

    # --- Metadados ---
    technician_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
    delivered_at = db.Column(db.DateTime, nullable=True)

    # -------------------------------------------------------
    # Status possíveis e seus rótulos em português
    # -------------------------------------------------------
    STATUS_LABELS = {
        'received':       ('Recebido',          'secondary'),
        'diagnosing':     ('Em diagnóstico',     'info'),
        'waiting_budget': ('Aguardando aprovação','warning'),
        'in_progress':    ('Em reparo',          'primary'),
        'waiting_parts':  ('Aguardando peça',    'warning'),
        'ready':          ('Pronto para retirada','success'),
        'delivered':      ('Entregue',           'dark'),
        'cancelled':      ('Cancelado',          'danger'),
    }

    @property
    def device_password(self) -> str | None:
        """Descriptografa e retorna a senha do aparelho."""
        if self._device_password:
            return decrypt_value(self._device_password)
        return None

    @device_password.setter
    def device_password(self, value: str | None):
        """Criptografa e armazena a senha do aparelho."""
        if value and value.strip():
            self._device_password = encrypt_value(value.strip())
        else:
            self._device_password = None

    @property
    def status_label(self) -> str:
        return self.STATUS_LABELS.get(self.status, ('Desconhecido', 'secondary'))[0]

    @property
    def status_badge(self) -> str:
        return self.STATUS_LABELS.get(self.status, ('Desconhecido', 'secondary'))[1]

    @property
    def is_pending(self) -> bool:
        return self.status not in ('delivered', 'cancelled')

    def mark_delivered(self):
        self.status = 'delivered'
        self.delivered_at = datetime.now(timezone.utc)
        db.session.commit()

    @classmethod
    def generate_os_number(cls) -> str:
        """Gera número de OS sequencial: OS-ANO-SEQUENCIAL (ex: OS-2024-0042)"""
        year = datetime.now(timezone.utc).year
        prefix = f"OS-{year}-"
        last = (
            cls.query
            .filter(cls.os_number.like(f"{prefix}%"))
            .order_by(cls.id.desc())
            .first()
        )
        if last:
            try:
                seq = int(last.os_number.split('-')[-1]) + 1
            except (ValueError, IndexError):
                seq = 1
        else:
            seq = 1
        return f"{prefix}{seq:04d}"

    @classmethod
    def search_by_client(cls, query: str):
        """Busca por nome, CPF ou número de OS."""
        q = query.strip()
        return cls.query.filter(
            db.or_(
                cls.os_number.ilike(f'%{q}%'),
                cls.client_name.ilike(f'%{q}%'),
                cls.client_cpf == q,
                cls.client_phone.ilike(f'%{q}%'),
            )
        ).order_by(
            # Pendentes primeiro, depois por data mais recente
            db.case(
                {status: 0 for status in ('received', 'diagnosing', 'waiting_budget',
                                          'in_progress', 'waiting_parts', 'ready')},
                value=cls.status,
                else_=1
            ),
            cls.created_at.desc()
        ).all()

    def __repr__(self):
        return f'<ServiceOrder {self.os_number} - {self.client_name}>'
