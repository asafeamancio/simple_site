"""
Execute este script UMA VEZ para gerar as chaves seguras do seu .env
    python setup_keys.py
"""
import secrets
from cryptography.fernet import Fernet

secret_key = secrets.token_hex(32)
encryption_key = Fernet.generate_key().decode()

print("\n" + "="*60)
print("  COPIE O CONTEÚDO ABAIXO PARA SEU ARQUIVO .env")
print("="*60)
print(f"""
FLASK_ENV=development

SECRET_KEY={secret_key}
ENCRYPTION_KEY={encryption_key}

STORE_NAME=TechFix Assistência Técnica
STORE_PHONE=(11) 99999-9999
STORE_ADDRESS=Rua Exemplo, 123 - Seu Bairro - Cidade/UF
STORE_CNPJ=00.000.000/0001-00
""")
print("="*60)
print("  ⚠️  NUNCA compartilhe estas chaves ou commite o .env!")
print("="*60 + "\n")
