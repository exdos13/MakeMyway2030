from __future__ import annotations

import argparse
import base64
import csv
import os
import re
import stat
from dataclasses import dataclass
from datetime import datetime
from email.utils import parseaddr
from pathlib import Path
from typing import Any, Iterable


SIGNUP_MARKERS = (
    "welcome",
    "verify your email",
    "confirm your email",
    "account created",
    "thanks for signing up",
    "thank you for signing up",
    "registration successful",
    "activate your account",
    "가입을 환영",
    "가입을 완료",
    "이메일 인증",
    "회원가입",
    "가입해 주셔서",
    "계정 생성",
)


@dataclass
class Candidate:
    domain: str
    message_count: int = 0
    latest_date: str = ""
    example_subject: str = ""

    def add_message(self, date: str, subject: str) -> None:
        self.message_count += 1
        if date >= self.latest_date:
            self.latest_date = date
            self.example_subject = subject


def _decode_part(data: str) -> str:
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8", errors="replace")


def _walk_payload(payload: dict[str, Any]) -> Iterable[dict[str, Any]]:
    yield payload
    for part in payload.get("parts", []):
        yield from _walk_payload(part)


def _header_map(payload: dict[str, Any]) -> dict[str, str]:
    return {
        str(header.get("name", "")).lower(): str(header.get("value", ""))
        for header in payload.get("headers", [])
    }


def _message_text(payload: dict[str, Any]) -> str:
    chunks = []
    for part in _walk_payload(payload):
        data = part.get("body", {}).get("data")
        if data and part.get("mimeType", "").startswith("text/"):
            chunks.append(_decode_part(data))
    return "\n".join(chunks)


def _sender_domain(sender: str) -> str | None:
    address = parseaddr(sender)[1]
    if "@" not in address:
        return None
    domain = address.rsplit("@", 1)[1].strip().lower().rstrip(".")
    if not domain or "." not in domain:
        return None
    try:
        return domain.encode("idna").decode("ascii")
    except UnicodeError:
        return None


def _message_date(internal_date: str) -> str:
    try:
        return datetime.fromtimestamp(int(internal_date) / 1000).date().isoformat()
    except (TypeError, ValueError, OSError):
        return ""


def find_signup_candidates(messages: Iterable[dict[str, Any]]) -> list[Candidate]:
    candidates: dict[str, Candidate] = {}
    for message in messages:
        payload = message.get("payload", {})
        headers = _header_map(payload)
        subject = headers.get("subject", "")
        text = f"{subject}\n{message.get('snippet', '')}\n{_message_text(payload)}".casefold()
        if not any(marker in text for marker in SIGNUP_MARKERS):
            continue

        domain = _sender_domain(headers.get("from", ""))
        if not domain:
            continue
        candidate = candidates.setdefault(domain, Candidate(domain=domain))
        candidate.add_message(_message_date(message.get("internalDate", "")), subject[:200])

    return sorted(candidates.values(), key=lambda item: item.domain)


def write_report(candidates: Iterable[Candidate], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as file:
        os.chmod(output, stat.S_IRUSR | stat.S_IWUSR)
        writer = csv.writer(file)
        writer.writerow(("site_domain", "signup_message_count", "latest_message_date", "latest_subject"))
        for candidate in candidates:
            writer.writerow(
                (candidate.domain, candidate.message_count, candidate.latest_date, candidate.example_subject)
            )


def scan_gmail(credentials_path: Path, token_path: Path, max_messages: int) -> list[Candidate]:
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as error:
        raise RuntimeError("Install dependencies with: python -m pip install -r requirements.txt") from error

    scopes = ["https://www.googleapis.com/auth/gmail.readonly"]
    credentials = None
    if token_path.exists():
        credentials = Credentials.from_authorized_user_file(str(token_path), scopes)
    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
    if not credentials or not credentials.valid:
        if not credentials_path.is_file():
            raise FileNotFoundError(f"OAuth client file not found: {credentials_path}")
        flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), scopes)
        credentials = flow.run_local_server(port=0)

    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(credentials.to_json(), encoding="utf-8")
    os.chmod(token_path, stat.S_IRUSR | stat.S_IWUSR)

    service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
    message_ids: list[str] = []
    page_token = None
    while len(message_ids) < max_messages:
        response = (
            service.users()
            .messages()
            .list(
                userId="me",
                q="in:anywhere -in:spam -in:trash",
                maxResults=min(100, max_messages - len(message_ids)),
                pageToken=page_token,
            )
            .execute()
        )
        message_ids.extend(item["id"] for item in response.get("messages", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            break

    messages = [
        service.users().messages().get(userId="me", id=message_id, format="full").execute()
        for message_id in message_ids[:max_messages]
    ]
    return find_signup_candidates(messages)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Find likely signup sites from Gmail messages; this tool does not delete accounts."
    )
    parser.add_argument("--credentials", type=Path, default=Path("credentials.json"))
    parser.add_argument(
        "--token",
        type=Path,
        default=Path.home() / ".account-cleanup" / "gmail-token.json",
    )
    parser.add_argument("--max-messages", type=int, default=500)
    parser.add_argument("--output", type=Path, default=Path("account-candidates.csv"))
    args = parser.parse_args()

    if not 1 <= args.max_messages <= 5000:
        parser.error("--max-messages must be between 1 and 5000")

    candidates = scan_gmail(args.credentials, args.token, args.max_messages)
    write_report(candidates, args.output)
    print(f"Found {len(candidates)} likely signup domains. Report saved to {args.output}")
    print("Review each site manually; no account deletion or unsubscribe action was performed.")


if __name__ == "__main__":
    main()
