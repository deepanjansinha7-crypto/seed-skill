---
name: seed-email
description: Gmail workspace for Seed. Searches the connected mailbox and creates unsent Gmail drafts. Never sends, forwards, deletes, archives, or modifies messages.
---

# Seed Email

This module provides a limited Gmail connection for inbox research and draft preparation.

## Commands

- `profile`: Show connected mailbox metadata.
- `search`: Search messages without changing them.
- `draft`: Create an unsent Gmail draft.

## Required environment variables

- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REFRESH_TOKEN`

Store these only in GitHub Actions Secrets or another secure environment. Never commit them or put them in frontend code.

## Required OAuth scopes

- `https://www.googleapis.com/auth/gmail.readonly`
- `https://www.googleapis.com/auth/gmail.compose`

## Safety boundaries

1. Search is read-only.
2. Draft creates an unsent draft in Gmail.
3. There is no send command or SMTP fallback.
4. Never add automatic sending, forwarding, deleting, or bulk messaging.
5. Review every draft manually in Gmail.
6. Any external outreach by a minor requires parent or guardian involvement.
7. Never use this module for unsolicited bulk email.
