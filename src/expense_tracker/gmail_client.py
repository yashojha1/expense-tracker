"""Gmail OAuth, batched reads, and secure PDF attachment delivery."""

import os
import re
import time
from email.utils import parseaddr
from http.client import RemoteDisconnected

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .config import CREDENTIALS_FILE, SCOPES, START_DATE, TOKEN_FILE


GMAIL_METADATA_BATCH_SIZE = 40
GMAIL_MINUTE_SPACING_SECONDS = 61
GMAIL_QUOTA_MAX_RETRIES = 5


def get_service():
    creds = None
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except (ValueError, KeyError):
            creds = None

    if creds and not creds.valid and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save_credentials(creds)
        except RefreshError:
            creds = None

    if not creds or not creds.valid:
        if not CREDENTIALS_FILE.exists():
            raise SystemExit(
                f"Missing {CREDENTIALS_FILE.name}. Download an OAuth Desktop client JSON "
                "from Google Cloud Console and configure the file path."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
        creds = flow.run_local_server(port=0)
        _save_credentials(creds)

    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _save_credentials(creds: Credentials) -> None:
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_token = TOKEN_FILE.with_suffix(TOKEN_FILE.suffix + ".tmp")
    temp_token.write_text(creds.to_json(), encoding="utf-8")
    os.chmod(temp_token, 0o600)
    temp_token.replace(TOKEN_FILE)


def send_pdf_attachment(
    service, pdf_bytes: bytes, filename: str, day_iso: str, recipient: str | None = None
) -> str:
    """Send a PDF attachment to the authenticated Gmail account or an explicit recipient."""
    import base64
    from email.message import EmailMessage

    if not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF content")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day_iso):
        raise ValueError("Invalid report date")
    if filename != f"expense-report-{day_iso}.pdf":
        raise ValueError("Invalid PDF filename")
    if len(pdf_bytes) > 10 * 1024 * 1024:
        raise ValueError("PDF exceeds the attachment limit")

    if recipient is None:
        profile = service.users().getProfile(userId="me").execute()
        recipient = profile["emailAddress"]

    if not recipient or "\n" in recipient or "\r" in recipient:
        raise ValueError("Invalid recipient")
    _parsed_name, parsed_address = parseaddr(recipient)
    if not parsed_address or "@" not in parsed_address:
        raise ValueError("Invalid recipient")

    message = EmailMessage()
    message["To"] = parsed_address
    message["Subject"] = f"Daily expense report - {day_iso}"
    message.set_content(
        f"Attached is the daily expense report for {day_iso}, as shown in the expense dashboard."
    )
    message.add_attachment(
        pdf_bytes, maintype="application", subtype="pdf", filename=filename
    )

    encoded = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
    sent = service.users().messages().send(userId="me", body={"raw": encoded}).execute()
    return sent["id"]


def list_message_ids(service, subject: str) -> list[str]:
    """All message IDs whose subject matches, following Gmail's pagination."""
    query = f'subject:"{subject}" after:{START_DATE}'
    ids: list[str] = []
    token = None
    while True:
        resp = (
            service.users()
            .messages()
            .list(userId="me", q=query, pageToken=token, maxResults=500)
            .execute()
        )
        ids += [m["id"] for m in resp.get("messages", [])]
        token = resp.get("nextPageToken")
        if not token:
            return ids


def fetch_message(service, message_id: str) -> dict:
    """Snippet and internalDate only. No body is downloaded."""
    return (
        service.users()
        .messages()
        .get(userId="me", id=message_id, format="metadata", metadataHeaders=["Subject"])
        .execute()
    )


def fetch_messages(
    service, message_subjects: dict[str, str]
) -> tuple[dict[str, dict], list[tuple[str, Exception]]]:
    """Fetch metadata in rate-limited batches, retrying only quota failures."""
    messages: dict[str, dict] = {}
    failures: list[tuple[str, Exception]] = []
    items = list(message_subjects.items())

    for offset in range(0, len(items), GMAIL_METADATA_BATCH_SIZE):
        pending = dict(items[offset : offset + GMAIL_METADATA_BATCH_SIZE])

        for attempt in range(GMAIL_QUOTA_MAX_RETRIES):
            chunk_messages: dict[str, dict] = {}
            chunk_failures: dict[str, Exception] = {}

            batch = service.new_batch_http_request()

            def callback(
                message_id: str,
                response: dict,
                exception,
                cm=chunk_messages,
                cf=chunk_failures,
            ):
                if exception:
                    cf[message_id] = exception
                else:
                    cm[message_id] = response

            for message_id in pending:
                batch.add(
                    service.users()
                    .messages()
                    .get(
                        userId="me",
                        id=message_id,
                        format="metadata",
                        metadataHeaders=["Subject"],
                    ),
                    callback=lambda request_id, response, exception, mid=message_id: (
                        callback(mid, response, exception)
                    ),
                    request_id=message_id,
                )

            try:
                batch.execute()
            except (
                HttpError,
                TimeoutError,
                RemoteDisconnected,
                ConnectionError,
            ) as exc:
                is_retryable = _is_quota_rate_limit(exc) or isinstance(
                    exc, (TimeoutError, RemoteDisconnected, ConnectionError)
                )
                if is_retryable:
                    if attempt + 1 < GMAIL_QUOTA_MAX_RETRIES:
                        _wait_after_quota(attempt)
                        continue
                    for message_id in pending:
                        failures.append((message_id, exc))
                    break
                for message_id in pending:
                    failures.append((message_id, exc))
                break

            retry_ids = {
                message_id: pending[message_id]
                for message_id, error in chunk_failures.items()
                if _is_quota_rate_limit(error)
            }

            messages.update(chunk_messages)
            for message_id, error in chunk_failures.items():
                if message_id not in retry_ids:
                    failures.append((message_id, error))

            if not retry_ids:
                break

            if attempt + 1 >= GMAIL_QUOTA_MAX_RETRIES:
                for message_id, error in chunk_failures.items():
                    if message_id in retry_ids:
                        failures.append((message_id, error))
                break

            pending = retry_ids
            _wait_after_quota(attempt)

    return messages, failures


def _is_quota_rate_limit(error: Exception) -> bool:
    """Return True only for Gmail quota/rate-limit HTTP failures."""
    status = getattr(error, "status_code", None)
    response = getattr(error, "resp", None)
    if status is None and response is not None:
        status = getattr(response, "status", None)

    text = str(error).lower()
    quota_marker = (
        "quota exceeded" in text
        or "ratelimitexceeded" in text
        or "total query cost" in text
    )
    return status in (403, 429) and quota_marker


def _wait_after_quota(attempt: int) -> None:
    # Gmail quota windows are minute-based. 61 seconds avoids retrying on the
    # exact boundary and gives the quota window enough time to reset.
    time.sleep(GMAIL_MINUTE_SPACING_SECONDS * (2**attempt))
