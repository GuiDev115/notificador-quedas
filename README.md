# Notificador de Quedas
Modulo independente para envio de alertas de queda por email (Gmail/SMTP) e Telegram, com opcao de anexar foto ou GIF.

## Requisitos
- Python 3.9+
- Servidor SMTP acessivel (ex.: Gmail com app password, Outlook, SMTP interno)
- Bot do Telegram (token + chat id)

## Instalação
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
# Este módulo usa apenas bibliotecas da stdlib; não há dependências extras.
```

## Configuracao de ambiente
Defina as variaveis (o script carrega `.env` automaticamente):
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seu_usuario
SMTP_PASSWORD=sua_senha_ou_app_password
SMTP_USE_TLS=1
SMTP_USE_SSL=0
EMAIL_FROM=alertas@exemplo.com
EMAIL_TO=destinatario@exemplo.com

ENABLE_EMAIL=1
ENABLE_TELEGRAM=1
TELEGRAM_BOT_TOKEN=123456789:ABCDEF...
TELEGRAM_CHAT_ID=123456789
TELEGRAM_DISABLE_NOTIFICATION=0
```

### Gmail (recomendado)
- Ative 2FA na conta Google.
- Gere um App Password e use em `SMTP_PASSWORD`.
- Mantenha `SMTP_HOST=smtp.gmail.com` e `SMTP_PORT=587`.

### Telegram
- Crie o bot com o `@BotFather` e copie o token.
- Descubra o `chat_id` abrindo `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates` apos enviar uma mensagem ao bot.
- Use esse valor em `TELEGRAM_CHAT_ID`.

## Uso manual
Envio sem anexo/midia:
```bash
python send_alert.py --subject "Alerta de Queda" --body "Foi detectada uma queda. Verifique o idoso."
```

Envio com foto ou GIF (por exemplo, frame salvo em `capturas_quedas/queda_*.jpg`):
```bash
python send_alert.py --media /home/guidev/Documentos/inovation-ufla/reconhecimento-queda/capturas_quedas/queda_20260327-085414-741792_1.jpg \
  --subject "Queda detectada" \
  --body "O sistema registrou uma queda. Anexo segue o frame da captura."
```

- O email inclui corpo HTML e versao texto plano.
- No Telegram, foto usa `sendPhoto` e GIF usa `sendAnimation`.
- Se a midia nao for imagem/GIF, o arquivo e enviado como documento no Telegram.

## Integracao com `fall_detection.py`
- Apos salvar o frame da queda, chame este script em um subprocesso.
- Exemplo rapido (subprocesso):
```python
import subprocess
subprocess.run([
    "python", "../notificador-quedas/send_alert.py",
    "--media", snapshot_path,
    "--subject", "Queda detectada",
    "--body", "Foi detectada uma queda. Verifique o idoso."
], check=True)
```
- Garanta que as variaveis de ambiente estejam carregadas antes de executar o detector.

## Observacoes
- Para Gmail, use App Password em contas com 2FA. Login com senha comum pode falhar.
- Se quiser enviar so por um canal:
  - Apenas email: `ENABLE_EMAIL=1` e `ENABLE_TELEGRAM=0`
  - Apenas Telegram: `ENABLE_EMAIL=0` e `ENABLE_TELEGRAM=1`
