# Notificador de Quedas
Módulo independente para envio de alertas de queda por e-mail, com opção de anexar a imagem capturada.

## Requisitos
- Python 3.9+
- Servidor SMTP acessível (ex.: Gmail com app password, Outlook, SMTP interno)

## Instalação
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
# Este módulo usa apenas bibliotecas da stdlib; não há dependências extras.
```

## Configuração de ambiente
Defina as variáveis (pode usar `.env` + `source .env`):
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seu_usuario
SMTP_PASSWORD=sua_senha_ou_app_password
SMTP_USE_TLS=1
EMAIL_FROM=alertas@exemplo.com
EMAIL_TO=destinatario@exemplo.com
```

## Uso manual
Envio sem anexo:
```bash
python send_alert.py --subject "Alerta de Queda" --body "Foi detectada uma queda. Verifique o idoso."
```

Envio com imagem (por exemplo, frame salvo em `capturas_quedas/queda_*.jpg`):
```bash
python send_alert.py --image /home/guidev/Documentos/inovation-ufla/reconhecimento-queda/capturas_quedas/queda_20260327-085414-741792_1.jpg \
  --subject "Queda detectada" \
  --body "O sistema registrou uma queda. Anexo segue o frame da captura."
```

- O e-mail agora inclui corpo HTML (tema escuro) e mantém versão texto plano + anexo.

## Integração com `fall_detection.py`
- Após salvar o frame da queda, chame este script em um subprocesso ou importando a função `send_email`.
- Exemplo rápido (subprocesso):
```python
import subprocess
subprocess.run([
    "python", "../notificador-quedas/send_alert.py",
    "--image", snapshot_path,
    "--subject", "Queda detectada",
    "--body", "Foi detectada uma queda. Verifique o idoso."
], check=True)
```
- Garanta que as variáveis de ambiente SMTP estejam exportadas antes de executar o detector.

## Observações
- Para Gmail, use "App Password" em contas com 2FA. Login com senha comum pode falhar.
- Se o provedor exigir SSL na porta 465, defina `SMTP_USE_TLS=0` e `SMTP_PORT=465`, ajustando o script para `smtplib.SMTP_SSL` se necessário.
