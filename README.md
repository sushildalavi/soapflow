# soapflow

soapflow turns a doctor-patient transcript into a SOAP note (Subjective,
Objective, Assessment, Plan). It has a FastAPI backend, a React frontend and
scripts for fine-tuning and evaluating note-generation models.

It is a research and portfolio project. It is not a medical device, most of its
API is unauthenticated, and it must not be used with real patient data. See
[HIPAA.md](HIPAA.md).

## What it does

- Generates a note from text, singly or in batches of up to ten, through one of
  six backends.
- Flags problems in the transcript and the note, such as missing speaker labels,
  sparse sections or an Objective section with no measurements.
- Transcribes uploaded audio with OpenAI `whisper-1` (API only).
- Stores notes in SQLite. The UI lists, reopens and deletes saved transcripts,
  and exports a generated note as JSON, text or a printout.
- Scores a note against a reference with ROUGE and BLEU, or with a completeness
  heuristic when there is no reference.
- Registers users and issues JWTs.
- Exposes request metrics for Prometheus and writes a request audit table.

## How it works

```
React UI  ->  FastAPI  ->  generator  ->  demo rules, OpenAI, Anthropic,
                 |            |           Groq, Ollama or MLX
                 |            v
                 |         validator  ->  note, warnings, metadata
                 v
              SQLite (users, saved notes, audit rows)
```

| Mode | What runs | Needs |
|---|---|---|
| `demo` | Keyword rules, no model | Nothing |
| `openai` | OpenAI chat completions | `OPENAI_API_KEY` |
| `anthropic` | Anthropic messages | `ANTHROPIC_API_KEY` |
| `groq` | Groq's OpenAI-compatible API | `GROQ_API_KEY` |
| `ollama` | A local Ollama server | The model pulled |
| `mlx` | mlx-lm, optionally with a LoRA adapter | Apple Silicon, `pip install mlx-lm` |

A request may name a mode. If it does not, the server uses `GENERATION_MODE`.
When that default is `demo`, generation stays local even if hosted-provider
keys are configured. Hosted providers must be selected explicitly with
`GENERATION_MODE` or a request-level `mode`; this prevents test and demo
transcripts from leaving the machine accidentally.

More detail is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Run locally

Requires Python 3.11 and Node.js 20.19+ or 22.12+.

Backend:

```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Frontend, in a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>. The dev server proxies `/api` to port 8000, and the
API documentation is at <http://localhost:8000/docs>.

`bash scripts/setup.sh` performs the installation steps and
`bash scripts/start.sh` starts both servers. The setup script uses whatever
`python3` is on your path.

## Run with Docker

Compose reads variables from a `.env` file next to `docker-compose.yml`:

```bash
cp .env.example .env    # set GRAFANA_ADMIN_PASSWORD and JWT_SECRET_KEY
docker compose up --build
```

| Service | Address |
|---|---|
| Frontend | <http://127.0.0.1:5173> |
| API | <http://127.0.0.1:8000> |
| Grafana (user `admin`) | <http://127.0.0.1:3001> |
| Prometheus | <http://127.0.0.1:9090> |
| MLflow | <http://127.0.0.1:5000> |
| Redis, Qdrant | ports 6379, 6333, 6334 |

- `GRAFANA_ADMIN_PASSWORD` is required; Compose stops without it. Grafana applies
  it only when it creates its data volume. To change the password later, run
  `docker compose exec grafana grafana cli admin reset-admin-password <new>`.
- `JWT_SECRET_KEY` is needed only for the auth routes.
- All ports listen on `127.0.0.1`. Do not expose them without adding
  authentication first.
- On macOS, AirPlay Receiver already uses port 5000. Turn it off or change the
  MLflow port mapping.
- The backend container receives only the variables listed in
  `docker-compose.yml`, which covers the `demo`, `openai` and `anthropic` modes.
- Grafana starts with no data source or dashboards.
- The Redis, Qdrant and MLflow services are provisioned, but the API does not use
  them from inside Compose (see [Limitations](#limitations)).

## Configuration

Locally, the backend reads `backend/.env`; start from
[`backend/.env.example`](backend/.env.example). The full list of settings is in
`backend/app/core/config.py`.

| Variable | Default | Purpose |
|---|---|---|
| `GENERATION_MODE` | `demo` | Mode used when a request names none |
| `JWT_SECRET_KEY` | empty | Token signing key, at least 32 characters |
| `DATABASE_URL` | SQLite file in `backend/` | SQLAlchemy URL; other databases need their driver installed |
| `ALLOWED_ORIGINS` | local dev origins | CORS origins, as a JSON list |
| `MIN_TRANSCRIPT_LENGTH`, `MAX_TRANSCRIPT_LENGTH` | 50, 20000 | Limits in characters |
| `VITE_API_ORIGIN`, `VITE_API_BASE_PATH` | empty, `/api/v1` | Frontend build-time API location |

Generate a signing key with `openssl rand -hex 32`. While it is missing or too
short, every `/api/v1/auth` route answers 503; the rest of the API works.

### Rotating old credentials

Earlier revisions committed a Grafana admin password and a JWT signing key. Both
remain in Git history, so treat them as public. Any installation that used them
needs a new `JWT_SECRET_KEY` (which invalidates existing tokens) and a Grafana
password reset with the command above.

## API

All paths are under `/api/v1`.

| Method and path | Purpose |
|---|---|
| `POST /generate`, `POST /batch-generate` | Generate one note, or up to ten |
| `GET /stream` | Server-sent events; token streaming for OpenAI and Anthropic, demo output otherwise |
| `POST /transcribe` | Audio upload (up to 25 MB) to text |
| `POST /evaluate` | Score a note |
| `GET`, `POST`, `DELETE /history` | List, save or clear notes |
| `GET`, `DELETE /history/{id}` | Read or delete one note |
| `POST /search` | Similarity search over indexed notes |
| `POST /auth/register`, `/auth/login`, `/auth/refresh`; `GET /auth/me` | Accounts and tokens |
| `GET /health`, `GET /stats` | Status and counts |
| `GET /demo-transcript`, `GET /demo-transcripts/list` | Eight built-in sample transcripts |

Prometheus metrics are at `/metrics`, outside the prefix.

## Tests

```bash
cd backend && pytest
cd frontend && npm run lint && npm run build && npm run test:run
```

The backend tests use an in-memory database and stub the hosted providers. Make
sure no provider keys are set in `backend/.env` or the shell when running them.

## Evaluation

The table below is a historical result recorded on 2026-05-02 on an Apple M3 with
16 GB of memory, against PriMock57 mock primary-care consultations. It has not
been reproduced since, and the dataset is not in this repository.

| Run | Examples | ROUGE-L | ROUGE-1 | Mean latency |
|---|---:|---:|---:|---:|
| Demo rules | 57 | 0.0947 | 0.1819 | 2 ms |
| Qwen 2.5 7B with one worked example (Ollama) | 57 | 0.1757 | 0.3223 | 57.6 s |

These are low absolute scores, and ROUGE overlap does not measure clinical
correctness. The other runs, including two failed fine-tunes, and the caveats are
in [evaluation/reports/comparison.md](evaluation/reports/comparison.md).

`scripts/evaluate_deid.py` measures redaction on three invented examples. With
Presidio installed it downloads a large spaCy model on first use.

## Training

`scribe_datasets/adapters/` converts public and credentialed clinical datasets
into one transcript-and-note format. `scripts/build_dataset_stack.py` builds
splits from whatever is present under `data/`, `training/scripts/` fine-tunes
with MLX or the OpenAI API, and `evaluation/scripts/` scores the results through
a running backend.

No data or adapter weights are committed, only the adapter configurations under
`adapters/`. `dvc.yaml` describes the pipeline, but the repository has no DVC
remote, and some stages expect files you must supply. The ablation scripts stop
any running `uvicorn app.main` process and overwrite their adapter directories.
Each dataset has its own access terms; check them before downloading.

## Limitations

- Only the `/auth` routes check identity. Anyone who can reach the API can
  generate notes and read or delete all saved history. The UI has no sign-in.
- Registration lets the caller choose any role, including `admin`. No route
  currently depends on a role.
- The de-identification service is used only by its evaluation. Transcripts go to
  hosted providers unredacted and are stored in plain text.
- Search returns nothing because no code indexes saved notes. It also expects
  Qdrant on `localhost`.
- The Redis cache, rate limiter and custom Prometheus metrics modules are not
  connected to the application.
- The voice recorder component and streaming hook are not used by the UI.
- `GET /stream` takes the transcript in the query string, where web server logs
  can record it.
- Audit rows do not record a user.
- Provider error messages are returned to the client.
- There are no database migrations; tables are created at startup.

## License

[MIT](LICENSE)
