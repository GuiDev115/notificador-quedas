# Notificador de Quedas

Projeto para enviar alertas de queda por:
- Email (SMTP/Gmail)
- Telegram (bot)
- Os dois canais ao mesmo tempo

Suporta envio:
- Sem midia
- Com foto
- Com GIF
- Com video

## Como funciona

O script principal `send_alert.py`:
1. Carrega variaveis do arquivo `.env` automaticamente.
2. Monta a mensagem de alerta com `--subject` e `--body`.
3. Se `--media` for informado, anexa a midia no email e no Telegram.
4. Envia nos canais habilitados pelas flags:
   - `ENABLE_EMAIL=1`
   - `ENABLE_TELEGRAM=1`

No Telegram, o tipo da midia e escolhido automaticamente:
- `.gif` -> `sendAnimation`
- `video/*` -> `sendVideo`
- `image/*` -> `sendPhoto`
- Outros -> `sendDocument`

## Requisitos

- Python 3.9+
- Conta de email SMTP (Gmail recomendado com App Password)
- Bot do Telegram com `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`

## Instalacao

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
```

Este projeto usa apenas bibliotecas da stdlib do Python.

## Configuracao do .env

Crie/edite o arquivo `.env` na raiz do projeto com:

```env
# SMTP / Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seu_email@gmail.com
SMTP_PASSWORD=sua_app_password
SMTP_USE_TLS=1
SMTP_USE_SSL=0
EMAIL_FROM=seu_email@gmail.com
EMAIL_TO=destinatario@gmail.com

# Canais
ENABLE_EMAIL=1
ENABLE_TELEGRAM=1

# Telegram
TELEGRAM_BOT_TOKEN=123456789:ABCDEF...
TELEGRAM_CHAT_ID=123456789
TELEGRAM_DISABLE_NOTIFICATION=0
TELEGRAM_TIMEOUT_SECONDS=120
TELEGRAM_RETRIES=2
```

## Comandos para iniciar e testar

Sempre ative o ambiente virtual antes:

```bash
source .venv/bin/activate
```

### 1) Somente Email (sem midia)

```bash
ENABLE_EMAIL=1 ENABLE_TELEGRAM=0 python3 send_alert.py \
  --subject "Alerta de Queda" \
  --body "Foi detectada uma queda. Verifique imediatamente."
```

### 2) Somente Telegram (sem midia)

```bash
ENABLE_EMAIL=0 ENABLE_TELEGRAM=1 python3 send_alert.py \
  --subject "Alerta de Queda" \
  --body "Foi detectada uma queda. Verifique imediatamente."
```

### 3) Email + Telegram juntos (sem midia)

```bash
ENABLE_EMAIL=1 ENABLE_TELEGRAM=1 python3 send_alert.py \
  --subject "Alerta de Queda" \
  --body "Foi detectada uma queda. Verifique imediatamente."
```

### 4) Somente Email com foto

```bash
ENABLE_EMAIL=1 ENABLE_TELEGRAM=0 python3 send_alert.py \
  --media anexos_teste/queda_20260401.jpg \
  --subject "Alerta de Queda (Foto)" \
  --body "Foto da queda em anexo."
```

### 5) Somente Telegram com foto

```bash
ENABLE_EMAIL=0 ENABLE_TELEGRAM=1 python3 send_alert.py \
  --media anexos_teste/queda_20260401.jpg \
  --subject "Alerta de Queda (Foto)" \
  --body "Foto da queda em anexo."
```

### 6) Email + Telegram juntos com foto

```bash
ENABLE_EMAIL=1 ENABLE_TELEGRAM=1 python3 send_alert.py \
  --media anexos_teste/queda_20260401.jpg \
  --subject "Alerta de Queda (Foto)" \
  --body "Foto da queda em anexo."
```

### 7) Somente Email com video

```bash
ENABLE_EMAIL=1 ENABLE_TELEGRAM=0 python3 send_alert.py \
  --media anexos_teste/queda.mp4 \
  --subject "Alerta de Queda (Video)" \
  --body "Video da queda em anexo."
```

### 8) Somente Telegram com video

```bash
ENABLE_EMAIL=0 ENABLE_TELEGRAM=1 TELEGRAM_TIMEOUT_SECONDS=240 TELEGRAM_RETRIES=2 python3 send_alert.py \
  --media anexos_teste/queda.mp4 \
  --subject "Alerta de Queda (Video)" \
  --body "Video da queda em anexo."
```

### 9) Email + Telegram juntos com video

```bash
ENABLE_EMAIL=1 ENABLE_TELEGRAM=1 TELEGRAM_TIMEOUT_SECONDS=240 TELEGRAM_RETRIES=2 python3 send_alert.py \
  --media anexos_teste/queda.mp4 \
  --subject "Alerta de Queda (Video)" \
  --body "Video da queda em anexo."
```

### 10) Envio em lote (separado) para varias midias

Exemplo enviando uma por vez (separado):

```bash
for arq in anexos_teste/queda_20260401.jpg anexos_teste/queda_202604012.jpg anexos_teste/queda.mp4; do
  ENABLE_EMAIL=1 ENABLE_TELEGRAM=0 python3 send_alert.py \
    --media "$arq" \
    --subject "Alerta de Queda" \
    --body "Midia enviada separadamente: $arq"
done
```

## Integracao com outro sistema

Se voce detectar a queda em outro projeto, chame o script por subprocesso:

```python
import subprocess

subprocess.run([
    "python3", "../notificador-quedas/send_alert.py",
    "--media", snapshot_path,
    "--subject", "Queda detectada",
    "--body", "Foi detectada uma queda. Verifique imediatamente.",
], check=True)
```

## Troubleshooting rapido

- Email falha autenticacao no Gmail:
  - Ative 2FA e use App Password em `SMTP_PASSWORD`.

- Telegram retorna 404:
  - Token invalido ou revogado.

- Telegram com timeout no video:
  - Aumente `TELEGRAM_TIMEOUT_SECONDS` para 180/240.
  - Aumente `TELEGRAM_RETRIES` para 2/3.

- Nao enviar em algum canal:
  - Verifique `ENABLE_EMAIL` e `ENABLE_TELEGRAM`.
