# 🚀 Guia de Deploy — TechFix Assistência

## Opção recomendada: Render.com (gratuito para começar)

### Por que Render?
- Plano gratuito funcional
- HTTPS automático (domínio `seusite.onrender.com`)
- Suporte a domínio próprio (ex: `techfix.com.br`)
- Fácil de migrar para plano pago quando crescer

---

## Passo a passo no Render.com

### 1. Coloque o código no GitHub

Instale o Git e rode no terminal dentro da pasta do projeto:

```bash
git init
git add .
git commit -m "primeiro commit"
```

Crie um repositório no GitHub (github.com) e siga as instruções para conectar.

> ⚠️ Confira que o arquivo `.env` está no `.gitignore` — ele NUNCA deve ir pro GitHub.

---

### 2. Crie uma conta no Render.com

Acesse https://render.com e cadastre-se (pode usar a conta do GitHub).

---

### 3. Crie o serviço web

1. Clique em **New → Web Service**
2. Conecte seu repositório GitHub
3. Render detecta o `render.yaml` automaticamente — clique em **Apply**

---

### 4. Configure as variáveis de ambiente

No painel do Render, vá em **Environment** e adicione:

| Variável         | Valor                              |
|------------------|------------------------------------|
| `FLASK_ENV`      | `production`                       |
| `SECRET_KEY`     | (Render pode gerar — clique "Generate") |
| `ENCRYPTION_KEY` | (rode `python setup_keys.py` e copie) |
| `STORE_NAME`     | Nome da sua loja                   |
| `STORE_PHONE`    | Telefone da loja                   |
| `STORE_ADDRESS`  | Endereço completo                  |
| `STORE_CNPJ`     | CNPJ da loja                       |

> ⚠️ ENCRYPTION_KEY é crítica — guarde em local seguro. Se perder, as senhas dos aparelhos no banco ficam ilegíveis.

---

### 5. Deploy

Clique em **Deploy** — o Render instala as dependências e inicia o servidor.

Seu site estará em: `https://techfix-assistencia.onrender.com`

---

## Domínio próprio (ex: techfix.com.br)

1. Compre o domínio em Registro.br, GoDaddy, Hostinger etc.
2. No Render → Settings → Custom Domains → Add Domain
3. Aponte o DNS conforme instruído pelo Render
4. HTTPS é configurado automaticamente

---

## Banco de dados em produção

O padrão usa **SQLite** (arquivo `.db` no servidor). Para mais robustez:

1. No Render, crie um **PostgreSQL** gratuito (New → PostgreSQL)
2. Copie a **Internal Database URL**
3. Adicione como variável de ambiente `DATABASE_URL`

O código já está preparado para PostgreSQL automaticamente.

---

## Atualizar o site depois

Sempre que alterar o código:

```bash
git add .
git commit -m "descrição da mudança"
git push
```

O Render detecta o push e faz o deploy automaticamente.

---

## Alternativas de hospedagem

| Serviço      | Grátis? | Observação                          |
|--------------|---------|-------------------------------------|
| Render.com   | ✅ Sim  | Recomendado — fácil, HTTPS grátis   |
| Railway.app  | ✅ Sim  | $5/mês de crédito grátis            |
| Fly.io       | ✅ Sim  | Mais técnico                        |
| PythonAnywhere | ✅ Sim | Simples, bom para iniciantes       |
| VPS (Hostinger, DigitalOcean) | 💰 Pago | Mais controle, ~R$20-50/mês |
