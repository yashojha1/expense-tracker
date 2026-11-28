"""Local HTTP endpoint used by the dashboard to email a generated PDF report."""

import base64
import binascii
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from googleapiclient.errors import HttpError

from .config import MAIL_TO
from .gmail_client import get_service, send_pdf_attachment


HOST = os.getenv("EXPENSE_TRACKER_MAIL_HOST", "127.0.0.1")
if HOST not in {"127.0.0.1", "localhost", "::1"}:
    raise SystemExit("EXPENSE_TRACKER_MAIL_HOST must be a loopback address")
PORT = int(os.getenv("EXPENSE_TRACKER_MAIL_PORT", "8787"))
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_REQUEST_BYTES = 14 * 1024 * 1024


class MailHandler(BaseHTTPRequestHandler):
    def _headers(self, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        origin = self.headers.get("Origin")
        if origin in {"http://localhost:5173", "http://127.0.0.1:5173"}:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_OPTIONS(self) -> None:
        self._headers(204)

    def do_POST(self) -> None:
        if self.path != "/api/daily-report/send":
            self._headers(404)
            self.wfile.write(json.dumps({"error": "Not found"}).encode())
            return

        origin = self.headers.get("Origin", "")
        if not re.match(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$", origin):
            self._headers(403)
            self.wfile.write(json.dumps({"error": "Forbidden"}).encode())
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
                raise ValueError("Invalid PDF upload size")
            payload = json.loads(self.rfile.read(content_length))
            filename = payload["filename"]
            day_iso = payload["dayISO"]
            pdf_bytes = base64.b64decode(payload["pdfBase64"], validate=True)

            if len(pdf_bytes) > MAX_UPLOAD_BYTES:
                raise ValueError("PDF exceeds the upload limit")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day_iso):
                raise ValueError("Invalid report date")
            expected_filename = f"expense-report-{day_iso}.pdf"
            if filename != expected_filename:
                raise ValueError("Invalid PDF filename")

            service = get_service()
            message_id = send_pdf_attachment(
                service,
                pdf_bytes,
                filename,
                day_iso,
                recipient=MAIL_TO,
            )
            self._headers(200)
            self.wfile.write(json.dumps({"ok": True, "messageId": message_id}).encode())
        except (
            binascii.Error,
            json.JSONDecodeError,
            KeyError,
            ValueError,
            HttpError,
            SystemExit,
        ) as exc:
            self._headers(400)
            self.wfile.write(json.dumps({"error": str(exc)}).encode())

    def log_message(self, format: str, *args: object) -> None:
        message = format.format(*args)
        print(f"{self.address_string()} - {message}")


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), MailHandler)
    print(f"Expense report mail server listening on http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
