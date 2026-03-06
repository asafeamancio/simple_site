"""
Desenvolvimento:  python run.py
Produção (local): gunicorn "run:app" --bind 0.0.0.0:8000
"""
import os
from app import create_app

# Detecta o ambiente pelo .env ou variável de ambiente do servidor
env = os.environ.get('FLASK_ENV', 'development')
app = create_app(env)

if __name__ == '__main__':
    is_dev = (env == 'development')
    app.run(
        host='127.0.0.1',
        port=int(os.environ.get('PORT', 5000)),
        debug=is_dev,
    )
