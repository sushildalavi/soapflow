# SOAPFlow

SOAPFlow turns raw doctor-patient transcripts into structured SOAP notes.

It is a local-first clinical documentation stack with a FastAPI backend, a React frontend, streaming generation, transcription support, note history, search, validation, and evaluation workflows.

## What it includes

- Multiple generation backends
- Whisper-based transcription
- PHI de-identification
- Streaming SOAP generation
- Note history and search
- Validation and evaluation
- Local demo and Docker support

## Quick start

```bash
make install
make frontend-install
make api
make frontend
```

Open the frontend in your browser and paste a transcript.

## Configuration

The backend reads local settings from `backend/.env`; start from
`backend/.env.example`. JWT authentication requires a unique key. Generate one
for local development with `openssl rand -hex 32` and set it as
`JWT_SECRET_KEY`. If it is missing or shorter than 32 characters, JWT
operations fail clearly. Do not use a sample or placeholder value in
production; inject the production key through a managed secret store.

## Docker

Compose reads variables from a `.env` file next to `docker-compose.yml`:

```bash
cp .env.example .env    # set GRAFANA_ADMIN_PASSWORD and JWT_SECRET_KEY
docker compose up --build
```

`GRAFANA_ADMIN_PASSWORD` is required. `JWT_SECRET_KEY` is only needed for the
auth routes. All published ports listen on `127.0.0.1`.

Earlier revisions committed a Grafana admin password and a JWT signing key.
Both remain in Git history and must not be reused. Grafana reads the password
only when it creates its data volume, so for an existing volume reset it with
`docker compose exec grafana grafana cli admin reset-admin-password <new>`.

## Features

- Audio or text input
- Streaming output
- Quality checks and warnings
- History and export
- Responsive frontend

## Notes

- The project supports several hosted and local model backends.
- It is designed for local clinical workflows and demo use.
- The backend and frontend can be run separately or together.

## Portfolio Proof

- Architecture and evaluation: [docs/PORTFOLIO_PROOF.md](docs/PORTFOLIO_PROOF.md)
- Verified metrics: [evaluation/reports/comparison.md](evaluation/reports/comparison.md) and [evaluation/reports/demo_results.json](evaluation/reports/demo_results.json)
- Demo and local mode: use the quick start commands above and keep the default path local-first
- Test commands: backend pytest, frontend `npm run build`
