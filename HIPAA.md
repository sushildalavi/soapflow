# HIPAA status

SOAPFlow is a research and portfolio project. It is not HIPAA compliant, has had
no risk assessment, and must not be used with protected health information.

## What exists

| Control | State in the code |
|---|---|
| De-identification | `services/deidentify.py` redacts text with Presidio, or with a few regular expressions when Presidio is unavailable. Only the evaluation code calls it. |
| Authentication | JWT access tokens (60 minutes) and refresh tokens (7 days), bcrypt password hashes. Enforced only on `/api/v1/auth/me`. |
| Roles | `admin`, `doctor` and `nurse`, chosen by the person registering. No route depends on them. |
| Audit trail | One `audit_logs` row per request with method and path, IP address, user agent, status and duration. The user is not recorded, and write failures are ignored. |
| Logging | The application's structured access log records request metadata, not bodies. Error messages from providers are logged and may echo input. |
| Encryption in transit | None. Terminate TLS in front of the services. |
| Encryption at rest | None. Transcripts and notes are plain text in the database. |

## What this means

- Transcripts sent in the `openai`, `anthropic` or `groq` modes leave the machine
  unredacted. So do audio files sent for transcription.
- Anyone with network access to the API can read and delete saved notes.
- `GET /api/v1/stream` puts the transcript in the URL.

## Required before any clinical use

At least: authentication and per-user authorisation on every route, redaction
before external calls, agreements with every vendor that receives data, TLS,
encryption at rest, a complete audit trail, retention and backup policies, a
formal risk assessment, and a review of whether the software is a regulated
medical device.

## Test data

Use invented data only in code, tests, fixtures and documentation. The
de-identification examples are in
`backend/tests/fixtures/synthetic_phi_examples.jsonl`. Their redaction scores say
nothing about performance on real clinical text.
