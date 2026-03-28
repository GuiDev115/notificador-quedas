import argparse
import os
import smtplib
import mimetypes
from email.message import EmailMessage
from pathlib import Path


def build_message(subject: str, body: str, sender: str, recipient: str, image_path: Path | None) -> EmailMessage:
    """Create an email with optional image attachment and HTML version."""
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient

    inline_image_html = ""
    inline_cid = "queda-img"
    image_bytes: bytes | None = None
    maintype: str | None = None
    subtype: str | None = None

    if image_path:
        if not image_path.exists():
            raise FileNotFoundError(f"Imagem nao encontrada: {image_path}")
        mime_type, _ = mimetypes.guess_type(image_path)
        maintype, subtype = (mime_type or "application/octet-stream").split("/", maxsplit=1)
        image_bytes = image_path.read_bytes()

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
            <body style="margin:0;padding:0;background:#0b1220;color:#e8ecf4;font-family: 'Segoe UI', Arial, sans-serif;">
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:24px 0;">
                    <tr>
                        <td align="center">
                            <table role="presentation" width="640" cellspacing="0" cellpadding="0" style="background:#111a2d;border:1px solid #1e2b45;border-radius:12px;padding:24px;">
                                <tr>
                                    <td style="font-size:18px;font-weight:600;color:#7dc4ff;">Alerta de Queda</td>
                                </tr>
                                <tr><td style="height:12px;"></td></tr>
                                <tr>
                                    <td style="font-size:15px;line-height:1.6;color:#e8ecf4;">
                                        {body}
                                    </td>
                                </tr>
                                <tr><td style="height:16px;"></td></tr>
                                <tr>
                                    <td style="background:#0f3255;color:#d7ecff;border-radius:10px;padding:14px 16px;font-size:14px;line-height:1.5;">
                                        <strong>O que fazer agora</strong><br>
                                        1) Contate o idoso imediatamente.<br>
                                        2) Verifique o anexo com o frame da queda.<br>
                                        3) Acione suporte ou emergencia conforme necessario.
                                    </td>
                                </tr>
                                {inline_image}
                                <tr><td style="height:16px;"></td></tr>
                                <tr>
                                    <td style="font-size:13px;color:#9fb7d6;">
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
    html_body = html_body_template.format(body=body, inline_image=inline_image_html)
    msg.add_alternative(html_body, subtype="html")

    if image_bytes and maintype == "image" and subtype:
        html_part = msg.get_payload()[-1]
        html_part.add_related(image_bytes, maintype=maintype, subtype=subtype, cid=f"<{inline_cid}>", filename=image_path.name)

    if image_bytes and maintype and subtype:
        msg.add_attachment(image_bytes, maintype=maintype, subtype=subtype, filename=image_path.name if image_path else None)
    return msg


def send_email(message: EmailMessage, host: str, port: int, username: str | None, password: str | None, use_tls: bool) -> None:
    if use_tls:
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

    parser = argparse.ArgumentParser(description="Envia alerta de queda por email com opcional de imagem.")
    parser.add_argument("--image", type=Path, help="Caminho da imagem capturada da queda", required=False)
    parser.add_argument("--subject", type=str, default="Alerta de Queda Detectada")
    parser.add_argument("--body", type=str, default="Foi detectada uma queda. Verifique o idoso imediatamente.")
    args = parser.parse_args()

    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASSWORD")
    smtp_tls = os.environ.get("SMTP_USE_TLS", "1") == "1"

    sender = os.environ.get("EMAIL_FROM")
    recipient = os.environ.get("EMAIL_TO")

    if not sender or not recipient:
        raise SystemExit("Defina EMAIL_FROM e EMAIL_TO nas variaveis de ambiente.")

    msg = build_message(args.subject, args.body, sender, recipient, args.image)
    send_email(msg, smtp_host, smtp_port, smtp_user, smtp_pass, smtp_tls)

    if args.image:
        print(f"Alerta enviado com anexo: {args.image}")
    else:
        print("Alerta enviado (sem anexo).")


if __name__ == "__main__":
    main()
