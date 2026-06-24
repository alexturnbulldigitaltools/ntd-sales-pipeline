"""
gmail_sender.py — Gmail API helper for NTD Sales Pipeline.

First-time use triggers a browser OAuth window.
Log in as the Gmail account you authorised in Google Cloud Console.
After authorising once, token.json is saved and reused automatically.
"""

import os
import base64
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

_HERE       = os.path.dirname(os.path.abspath(__file__))
CREDS_FILE  = os.path.join(_HERE, "credentials.json")
TOKEN_FILE  = os.path.join(_HERE, "token.json")


def get_gmail_service():
    """
    Return an authenticated Gmail API service object.

    On first call (no token.json): opens a browser window for OAuth.
    Log in with the Gmail account you set up in Google Cloud Console.
    On subsequent calls: reuses token.json, silently refreshing if expired.
    """
    if not os.path.exists(CREDS_FILE):
        raise FileNotFoundError(
            f"credentials.json not found at:\n  {CREDS_FILE}\n"
            "Download it from Google Cloud Console → APIs & Services → Credentials."
        )

    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # ── BROWSER WINDOW WILL OPEN HERE ──────────────────────────────
            # Log in with the Gmail account authorised in Google Cloud Console.
            flow  = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as fh:
            fh.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def send_email(to: str, subject: str, body: str) -> str:
    """
    Send a plain-text email via the Gmail API.

    Parameters
    ----------
    to      : recipient email address
    subject : email subject line
    body    : plain-text body

    Returns
    -------
    Gmail message ID (str) on success.

    Raises
    ------
    FileNotFoundError  if credentials.json is missing
    google.auth.exceptions.* on auth failures
    googleapiclient.errors.HttpError on API errors
    """
    service = get_gmail_service()
    msg = MIMEText(body, "plain", "utf-8")
    msg["to"]      = to
    msg["subject"] = subject
    raw     = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    result  = service.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()
    return result["id"]


def check_credentials() -> dict:
    """
    Validate that credentials.json and (if present) token.json
    are correctly structured. Returns a status dict for diagnostics.
    Does NOT open a browser or make any API calls.
    """
    import json
    status = {
        "credentials_file_exists": os.path.exists(CREDS_FILE),
        "token_file_exists":       os.path.exists(TOKEN_FILE),
        "credentials_valid":       False,
        "token_valid":             False,
        "scopes_ok":               False,
        "errors":                  [],
    }

    if status["credentials_file_exists"]:
        try:
            with open(CREDS_FILE) as f:
                d = json.load(f)
            inner = d.get("installed") or d.get("web") or {}
            status["credentials_valid"] = bool(
                inner.get("client_id") and inner.get("client_secret")
            )
            if not status["credentials_valid"]:
                status["errors"].append("credentials.json missing client_id or client_secret")
        except Exception as e:
            status["errors"].append(f"credentials.json parse error: {e}")

    if status["token_file_exists"]:
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
            status["token_valid"] = True
            status["scopes_ok"]   = set(SCOPES).issubset(set(creds.scopes or []))
        except Exception as e:
            status["errors"].append(f"token.json error: {e}")

    return status
