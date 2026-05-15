import argparse
import json
import os
import socket
import smtplib
import mimetypes
import time
import urllib.parse
import urllib.error
import urllib.request
from email.message import EmailMessage
from pathlib import Path


def build_message(subject: str, body: str, sender: str, recipient: str, media_path: Path | None) -> EmailMessage:
    """Create an email with optional media attachment and HTML version."""
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient

    inline_image_html = ""
    inline_cid = "queda-img"
    image_bytes: bytes | None = None
    maintype: str | None = None
    subtype: str | None = None

    if media_path:
        if not media_path.exists():
            raise FileNotFoundError(f"Midia nao encontrada: {media_path}")
        mime_type, _ = mimetypes.guess_type(media_path)
        maintype, subtype = (mime_type or "application/octet-stream").split("/", maxsplit=1)
        image_bytes = media_path.read_bytes()

        if maintype == "image":
            inline_image_html = f"""
                                <tr><td style=\"height:16px;\"></td></tr>
                                <tr>
                                    <td style=\"text-align:center;\">
                                        <img src=\"cid:{inline_cid}\" alt=\"Frame da queda\" style=\"max-width:100%;border:1px solid #1e2b45;border-radius:10px;\" />
                                    </td>
                                </tr>
            """

    msg.set_content(body)

    html_body_template = """
        <html>
            <head>
                <meta name="color-scheme" content="light dark">
                <meta name="supported-color-schemes" content="light dark">
                <style>
                    @media (prefers-color-scheme: dark) {
                        .mail-bg { background: #0b1220 !important; }
                        .mail-card { background: #111a2d !important; border-color: #1e2b45 !important; }
                        .mail-title { color: #7dc4ff !important; }
                        .mail-text { color: #e8ecf4 !important; }
                        .mail-box { background: #0f3255 !important; color: #d7ecff !important; }
                        .mail-note { color: #9fb7d6 !important; }
                    }
                </style>
            </head>
            <body class="mail-bg" style="margin:0;padding:0;background:#f5f7fb;color:#1f2937;font-family:'Segoe UI',Arial,sans-serif;">
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:24px 0;">
                    <tr>
                        <td align="center">
                            <table class="mail-card" role="presentation" width="640" cellspacing="0" cellpadding="0" style="background:#ffffff;border:1px solid #dbe4f0;border-radius:12px;padding:24px;">
                                <tr>
                                    <td class="mail-title" style="font-size:18px;font-weight:600;color:#0f4a8a;">Alerta de Queda</td>
                                </tr>
                                <tr><td style="height:12px;"></td></tr>
                                <tr>
                                    <td class="mail-text" style="font-size:15px;line-height:1.6;color:#1f2937;">
                                        {body}
                                    </td>
                                </tr>
                                <tr><td style="height:16px;"></td></tr>
                                <tr>
                                    <td class="mail-box" style="background:#eaf3ff;color:#133a66;border-radius:10px;padding:14px 16px;font-size:14px;line-height:1.5;">
                                        <strong>O que fazer agora</strong><br>
                                        1) Contate o idoso imediatamente.<br>
                                        2) Verifique o anexo com o frame da queda.<br>
                                        3) Acione suporte ou emergencia conforme necessario.
                                    </td>
                                </tr>
                                {inline_image}
                                <tr><td style="height:16px;"></td></tr>
                                <tr>
                                    <td class="mail-note" style="font-size:13px;color:#5b6c84;">
                                        Se o anexo nao aparecer, confira a versao de texto ou baixe diretamente na plataforma de e-mail.
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                </table>
            </body>
        </html>
        """
    html_body = (
        html_body_template
        .replace("{body}", body)
        .replace("{inline_image}", inline_image_html)
    )
    msg.add_alternative(html_body, subtype="html")

    if image_bytes and maintype == "image" and subtype:
        html_part = msg.get_payload()[-1]
        html_part.add_related(image_bytes, maintype=maintype, subtype=subtype, cid=f"<{inline_cid}>", filename=media_path.name)

    if image_bytes and maintype and subtype:
        msg.add_attachment(image_bytes, maintype=maintype, subtype=subtype, filename=media_path.name if media_path else None)
    return msg


def send_email(
    message: EmailMessage,
    host: str,
    port: int,
    username: str | None,
    password: str | None,
    use_tls: bool,
    use_ssl: bool,
) -> None:
    if use_ssl:
        with smtplib.SMTP_SSL(host, port) as server:
            if username and password:
                server.login(username, password)
            server.send_message(message)
    elif use_tls:
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            if username and password:
                server.login(username, password)
            server.send_message(message)
    else:
        with smtplib.SMTP(host, port) as server:
            if username and password:
                server.login(username, password)
            server.send_message(message)


def build_multipart_form_data(fields: dict[str, str], files: list[tuple[str, str, str, bytes]]) -> tuple[bytes, str]:
    boundary = "----PythonFormBoundaryNotificadorQuedas"
    parts: list[bytes] = []

    for key, value in fields.items():
        parts.extend(
            [
                f"--{boundary}\r\n".encode(),
                f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode(),
                value.encode("utf-8"),
                b"\r\n",
            ]
        )

    for field_name, file_name, content_type, file_bytes in files:
        parts.extend(
            [
                f"--{boundary}\r\n".encode(),
                (
                    f'Content-Disposition: form-data; name="{field_name}"; '
                    f'filename="{file_name}"\r\n'
                ).encode(),
                f"Content-Type: {content_type}\r\n\r\n".encode(),
                file_bytes,
                b"\r\n",
            ]
        )

    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), boundary


def telegram_api_request(
    bot_token: str,
    method: str,
    body: bytes,
    content_type: str,
    timeout_seconds: int,
    retries: int,
) -> dict:
    url = f"https://api.telegram.org/bot{bot_token}/{method}"
    last_error: Exception | None = None

    for attempt in range(retries + 1):
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": content_type},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as response:
                payload = response.read().decode("utf-8")
            data = json.loads(payload)
            if not data.get("ok", False):
                raise RuntimeError(f"Falha no Telegram ({method}): {data.get('description', 'erro desconhecido')}")
            return data
        except urllib.error.HTTPError as exc:
            error_payload = ""
            try:
                raw = exc.read().decode("utf-8")
                parsed = json.loads(raw)
                error_payload = parsed.get("description", raw)
            except Exception:
                error_payload = str(exc)
            raise RuntimeError(f"Falha HTTP no Telegram ({method}): {error_payload}") from exc
        except (TimeoutError, socket.timeout, urllib.error.URLError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            break

    raise RuntimeError(
        f"Timeout/rede ao enviar para Telegram ({method}) apos {retries + 1} tentativa(s). "
        "Aumente TELEGRAM_TIMEOUT_SECONDS ou verifique a conexao."
    ) from last_error


def send_telegram_alert(
    bot_token: str,
    chat_id: str,
    subject: str,
    body: str,
    media_path: Path | None,
    disable_notification: bool,
    timeout_seconds: int,
    retries: int,
) -> None:
    caption = f"{subject}\n\n{body}".strip()

    if not media_path:
        form = urllib.parse.urlencode(
            {
                "chat_id": chat_id,
                "text": caption,
                "disable_notification": "true" if disable_notification else "false",
            }
        ).encode("utf-8")
        telegram_api_request(
            bot_token,
            "sendMessage",
            form,
            "application/x-www-form-urlencoded",
            timeout_seconds,
            retries,
        )
        return

    if not media_path.exists():
        raise FileNotFoundError(f"Arquivo de midia nao encontrado: {media_path}")

    mime_type, _ = mimetypes.guess_type(media_path)
    content_type = mime_type or "application/octet-stream"
    media_bytes = media_path.read_bytes()
    extension = media_path.suffix.lower()

    if extension == ".gif":
        method = "sendAnimation"
        file_field = "animation"
    elif content_type.startswith("video/"):
        method = "sendVideo"
        file_field = "video"
    elif content_type.startswith("image/"):
        method = "sendPhoto"
        file_field = "photo"
    else:
        method = "sendDocument"
        file_field = "document"

    # Caption de midia no Telegram costuma ter limite menor que mensagens comuns.
    caption_media = caption[:1024]
    fields = {
        "chat_id": chat_id,
        "caption": caption_media,
        "disable_notification": "true" if disable_notification else "false",
    }
    if method == "sendVideo":
        fields["supports_streaming"] = "true"

    multipart_body, boundary = build_multipart_form_data(
        fields=fields,
        files=[(file_field, media_path.name, content_type, media_bytes)],
    )
    telegram_api_request(
        bot_token,
        method,
        multipart_body,
        f"multipart/form-data; boundary={boundary}",
        timeout_seconds,
        retries,
    )


def main() -> None:
    # Carrega variáveis de um .env local (sem dependências externas)
    env_path = Path(".env")
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", maxsplit=1)
            key = key.strip()
            # Remove comentários inline após o valor (ex.: PORT=587 # dica)
            value = value.split("#", maxsplit=1)[0].strip()
            value = value.strip('"').strip("'")
            os.environ.setdefault(key, value)

    parser = argparse.ArgumentParser(description="Envia alerta de queda por email (Gmail/SMTP) e Telegram, com opcional de foto, GIF ou video.")
    parser.add_argument("--media", "--image", dest="media", type=Path, help="Caminho de foto, GIF ou video da queda", required=False)
    parser.add_argument("--subject", type=str, default="Alerta de Queda Detectada")
    parser.add_argument("--body", type=str, default="Foi detectada uma queda. Verifique o idoso imediatamente.")
    args = parser.parse_args()

    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASSWORD")
    smtp_tls = os.environ.get("SMTP_USE_TLS", "1") == "1"
    smtp_ssl = os.environ.get("SMTP_USE_SSL", "0") == "1"
    enable_email = os.environ.get("ENABLE_EMAIL", "1") == "1"

    sender = os.environ.get("EMAIL_FROM")
    recipient = os.environ.get("EMAIL_TO")
    telegram_bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    telegram_chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    telegram_disable_notification = os.environ.get("TELEGRAM_DISABLE_NOTIFICATION", "0") == "1"
    telegram_timeout_seconds = int(os.environ.get("TELEGRAM_TIMEOUT_SECONDS", "120"))
    telegram_retries = int(os.environ.get("TELEGRAM_RETRIES", "2"))
    enable_telegram = os.environ.get("ENABLE_TELEGRAM", "1") == "1"

    if telegram_timeout_seconds < 10:
        telegram_timeout_seconds = 10
    if telegram_retries < 0:
        telegram_retries = 0

    sent_any = False

    if enable_email:
        if not sender or not recipient:
            raise SystemExit("Defina EMAIL_FROM e EMAIL_TO nas variaveis de ambiente para envio por email.")

        msg = build_message(args.subject, args.body, sender, recipient, args.media)
        send_email(msg, smtp_host, smtp_port, smtp_user, smtp_pass, smtp_tls, smtp_ssl)
        sent_any = True
        if args.media:
            print(f"Email enviado com anexo: {args.media}")
        else:
            print("Email enviado (sem anexo).")

    if enable_telegram:
        if not telegram_bot_token or not telegram_chat_id:
            raise SystemExit("Defina TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID para envio por Telegram.")

        send_telegram_alert(
            bot_token=telegram_bot_token,
            chat_id=telegram_chat_id,
            subject=args.subject,
            body=args.body,
            media_path=args.media,
            disable_notification=telegram_disable_notification,
            timeout_seconds=telegram_timeout_seconds,
            retries=telegram_retries,
        )
        sent_any = True
        if args.media:
            print(f"Telegram enviado com midia: {args.media}")
        else:
            print("Telegram enviado (sem midia).")

    if not sent_any:
        raise SystemExit("Nenhum canal habilitado. Use ENABLE_EMAIL=1 e/ou ENABLE_TELEGRAM=1.")


if __name__ == "__main__":
    main()
