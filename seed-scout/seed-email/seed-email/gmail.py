#!/usr/bin/env python3
"""Restricted Gmail helper for Seed: profile, read-only search, and unsent drafts."""

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage

TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://gmail.googleapis.com/gmail/v1/users/me"


class GmailError(Exception):
    pass


def request_json(url, method="GET", data=None, headers=None):
    req = urllib.request.Request(
        url, data=data, headers=headers or {}, method=method
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read(1000).decode("utf-8", "replace")
        raise GmailError(f"Google API HTTP {exc.code}: {detail}")
    except urllib.error.URLError as exc:
        raise GmailError(f"Network error: {exc.reason}")

    try:
        return json.loads(raw.decode("utf-8")) if raw else {}
    except ValueError:
        raise GmailError("Google returned an unreadable response")


def access_token():
    required = (
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET",
        "GOOGLE_REFRESH_TOKEN",
    )
    missing = [key for key in required if not os.environ.get(key)]

    if missing:
        raise GmailError(
            "Missing environment secrets: " + ", ".join(missing)
        )

    payload = urllib.parse.urlencode({
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["GOOGLE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()

    result = request_json(
        TOKEN_URL,
        method="POST",
        data=payload,
        headers={
            "Content-Type": "application/x-www-form-urlencoded"
        },
    )

    token = result.get("access_token")
    if not token:
        raise GmailError("Google did not return an access token.")

    return token


def api(path, token, params=None, method="GET", payload=None):
    url = API + path

    if params:
        url += "?" + urllib.parse.urlencode(params)

    headers = {"Authorization": "Bearer " + token}
    data = None

    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"

    return request_json(
        url, method=method, data=data, headers=headers
    )


def show_profile(token):
    result = api("/profile", token)

    print(json.dumps({
        "emailAddress": result.get("emailAddress"),
        "messagesTotal": result.get("messagesTotal"),
        "threadsTotal": result.get("threadsTotal"),
    }, indent=2))


def search_messages(token, query, limit):
    result = api(
        "/messages",
        token,
        {"q": query, "maxResults": limit},
    )

    rows = []

    for item in result.get("messages", []):
        detail = api(
            "/messages/" + urllib.parse.quote(item["id"], safe=""),
            token,
            {
                "format": "metadata",
                "metadataHeaders": [
                    "From", "To", "Subject", "Date"
                ],
            },
        )

        headers = {
            h.get("name", "").lower(): h.get("value", "")
            for h in detail.get("payload", {}).get("headers", [])
        }

        rows.append({
            "id": item["id"],
            "threadId": item.get("threadId"),
            "from": headers.get("from"),
            "to": headers.get("to"),
            "subject": headers.get("subject"),
            "date": headers.get("date"),
            "snippet": detail.get("snippet", ""),
        })

    print(json.dumps({
        "resultSizeEstimate": result.get(
            "resultSizeEstimate", 0
        ),
        "messages": rows,
    }, indent=2, ensure_ascii=False))


def create_draft(token, recipient, subject, body):
    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    encoded = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode().rstrip("=")

    result = api(
        "/drafts",
        token,
        method="POST",
        payload={"message": {"raw": encoded}},
    )

    print(json.dumps({
        "created": True,
        "draftId": result.get("id"),
        "messageId": result.get("message", {}).get("id"),
        "sent": False,
    }, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="Seed's restricted Gmail helper"
    )

    sub = parser.add_subparsers(
        dest="command", required=True
    )

    sub.add_parser("profile")

    search = sub.add_parser("search")
    search.add_argument("--query", required=True)
    search.add_argument("--limit", type=int, default=10)

    draft = sub.add_parser("draft")
    draft.add_argument("--to", required=True)
    draft.add_argument("--subject", required=True)
    draft.add_argument("--body-file", required=True)

    args = parser.parse_args()

    try:
        token = access_token()

        if args.command == "profile":
            show_profile(token)

        elif args.command == "search":
            if not 1 <= args.limit <= 25:
                raise GmailError(
                    "--limit must be between 1 and 25"
                )
            search_messages(
                token, args.query, args.limit
            )

        elif args.command == "draft":
            if not os.path.isfile(args.body_file):
                raise GmailError("Body file not found.")

            with open(
                args.body_file, encoding="utf-8"
            ) as handle:
                body = handle.read()

            if not body.strip():
                raise GmailError("Email body is empty.")

            if len(body) > 20000:
                raise GmailError("Email body is too long.")

            create_draft(
                token, args.to, args.subject, body
            )

    except (GmailError, OSError, ValueError) as exc:
        print(
            "Seed Gmail error: " + str(exc),
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
