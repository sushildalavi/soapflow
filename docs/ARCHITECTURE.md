# Architecture

## Backend (`backend/app/`)

| Path | Contents |
|---|---|
| `main.py` | Application setup, CORS, router registration, Prometheus instrumentation |
| `core/` | Settings, JWT and password handling, logging, request middleware, errors |
| `api/routes/` | One module per route group |
| `services/` | Generation, streaming, validation, evaluation, transcription, de-identification, search |
| `db/` | SQLAlchemy engine and models |
| `schemas/` | Pydantic request and response models |

`core/limiter.py`, `core/metrics.py` and `services/cache.py` are not imported by
the application.

## Generation request

`POST /api/v1/generate`:

1. `RequestIDMiddleware` assigns a request ID and, after the response, writes an
   access log line and an `audit_logs` row. Neither includes request bodies.
2. The route checks the transcript length.
3. `validate_transcript` produces transcript warnings.
4. `generate_soap` picks the mode and calls the matching backend. Model output is
   parsed as JSON, with a repair step for a truncated tail, and normalised to the
   four sections. Missing sections become `Not documented.`
5. `validate_soap_note` adds warnings about the note.

The route does not save anything. The client saves a note with
`POST /api/v1/history`.

`GET /api/v1/stream` has its own path in `services/streaming.py`: it forwards
tokens from OpenAI or Anthropic and otherwise emits the demo note one character at
a time. It does not validate or normalise the output.

## Data

SQLite by default, at `backend/soapflow.db` (`/data/soapflow.db` in Docker).
Tables are `users`, `soap_notes` and `audit_logs`, created at startup.

## Search

`services/search.py` embeds text with `pritamdeka/S-PubMedBert-MS-MARCO` and
queries a 768-dimension Qdrant collection on `localhost:6333`. `index_note` has no
caller, so the collection stays empty. The listed fallback model produces
384-dimension vectors and would not fit that collection.

## Frontend (`frontend/src/`)

| Path | Contents |
|---|---|
| `App.tsx` | Single-page layout |
| `lib/api.ts` | Fetch wrapper for the backend |
| `lib/utils.ts` | Formatting, export and print helpers |
| `hooks/` | Generation, history and toast state |
| `components/ui/` | Local UI primitives |
| `components/soap/` | Transcript input, note sections, warnings and metadata |
| `components/history/`, `components/settings/`, `components/evaluation/` | Side panels and scoring |

`hooks/useStream.ts` and `components/voice/VoiceRecorder.tsx` exist but nothing
renders or calls them.

In Docker the built files are served by nginx, which proxies `/api/` to the
backend.

## Datasets and training

`scribe_datasets/adapters/` yields a common `SOAPExample` record from each source.
`scripts/build_dataset_stack.py` writes `train`, `val`, `test` and `style` JSONL
files and a manifest, skipping sources that are not available.
`training/scripts/prepare_mlx_data.py` converts those splits for mlx-lm.
