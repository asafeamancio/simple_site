"""
Criptografia simétrica Fernet para dados sensíveis (ex: senha do aparelho).
A chave ENCRYPTION_KEY deve estar no .env — sem ela, não há descriptografia.
"""
import os
from cryptography.fernet import Fernet, InvalidToken
from flask import current_app


def _get_fernet() -> Fernet:
    key = current_app.config.get('ENCRYPTION_KEY')
    if not key:
        raise RuntimeError(
            "ENCRYPTION_KEY não configurada! "
            "Gere uma com: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
        )
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_value(value: str) -> str:
    """Criptografa uma string e retorna a versão criptografada como string."""
    f = _get_fernet()
    return f.encrypt(value.encode('utf-8')).decode('utf-8')


def decrypt_value(encrypted: str) -> str | None:
    """Descriptografa um valor. Retorna None se inválido ou chave errada."""
    try:
        f = _get_fernet()
        return f.decrypt(encrypted.encode('utf-8')).decode('utf-8')
    except (InvalidToken, Exception):
        return None


def generate_new_key() -> str:
    """Utilitário para gerar uma nova chave Fernet."""
    return Fernet.generate_key().decode('utf-8')
