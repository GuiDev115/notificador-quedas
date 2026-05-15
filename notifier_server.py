from __future__ import annotations

import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from src.send_alert import build_message, send_email, send_telegram_alert


def _load_dotenv(dotenv_path: Path) -> None:
    if not dotenv_path.exists():
        return
    for line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", maxsplit=1)
        key = key.strip()
        value = value.split("#", maxsplit=1)[0].strip()
        value = value.strip('"').strip("'")
        os.environ.setdefault(key, value)


def _json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict[str, Any]) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _read_json_body(handler: BaseHTTPRequestHandler, max_bytes: int = 256_000) -> Any:
    length = int(handler.headers.get("Content-Length", "0") or "0")
    if length <= 0:
        raise ValueError("body vazio")
    if length > max_bytes:
        raise ValueError("body grande demais")
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"json invalido: {exc}") from exc


def _send_notification(subject: str, body: str, media_path: Path | None) -> None:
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
            raise RuntimeError("Defina EMAIL_FROM e EMAIL_TO para envio por email.")
        msg = build_message(subject, body, sender, recipient, media_path)
        send_email(msg, smtp_host, smtp_port, smtp_user, smtp_pass, smtp_tls, smtp_ssl)
        sent_any = True

    if enable_telegram:
        if not telegram_bot_token or not telegram_chat_id:
            raise RuntimeError("Defina TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID para envio por Telegram.")
        send_telegram_alert(
            bot_token=telegram_bot_token,
            chat_id=telegram_chat_id,
            subject=subject,
            body=body,
            media_path=media_path,
            disable_notification=telegram_disable_notification,
            timeout_seconds=telegram_timeout_seconds,
            retries=telegram_retries,
        )
        sent_any = True

    if not sent_any:
        raise RuntimeError("Nenhum canal habilitado. Use ENABLE_EMAIL=1 e/ou ENABLE_TELEGRAM=1.")


class NotifierRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        print(f"[notificador] {self.address_string()} - {format % args}")

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/health":
            _json_response(self, 200, {"status": "ok"})
            return
        _json_response(self, 404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/notify":
            _json_response(self, 404, {"error": "not_found"})
            return

        try:
            data = _read_json_body(self)
        except ValueError as exc:
            _json_response(self, 400, {"error": "bad_request", "detail": str(exc)})
            return

        if not isinstance(data, dict):
            _json_response(self, 400, {"error": "bad_request", "detail": "payload deve ser objeto"})
            return

        subject = str(data.get("subject", "Alerta de Queda"))
        body = str(data.get("body", "Foi detectada uma queda. Verifique o idoso."))
        media_path_raw = data.get("media_path")
        media_path = Path(str(media_path_raw)) if media_path_raw else None

        try:
            _send_notification(subject=subject, body=body, media_path=media_path)
        except Exception as exc:
            _json_response(self, 500, {"error": "send_failed", "detail": str(exc)})
            return

        _json_response(self, 200, {"status": "sent"})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Microsservico HTTP do notificador de quedas")
    parser.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "9000")))
    args = parser.parse_args(argv)

    _load_dotenv(Path(__file__).resolve().parent / ".env")

    httpd = ThreadingHTTPServer((args.host, args.port), NotifierRequestHandler)
    print(f"[notificador] escutando em http://{args.host}:{args.port}")
    httpd.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
