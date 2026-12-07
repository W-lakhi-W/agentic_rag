# Agentic RAG

A document question-answering API built with FastAPI. Users can register, upload
PDFs, create chats, and ask questions grounded in the documents they have
uploaded. The application stores account and chat metadata in PostgreSQL,
indexes document chunks in Chroma, and uses Groq for chat completions.

## Features

- JWT-based registration, login, and access-token refresh
- Password hashing with Argon2
- Authenticated PDF upload, listing, viewing, and deletion
- PDF text extraction, chunking, and semantic search
- User-scoped chat history and document retrieval
- FastAPI interactive API documentation
- Render deployment configuration with a health-check endpoint

## Technology

- Python 3.14+
- FastAPI and SQLAlchemy
- PostgreSQL with Psycopg
- Chroma and FastEmbed (`BAAI/bge-small-en-v1.5`)
- LangChain and Groq
- PyMuPDF and PyPDF
- `uv` for dependency management

## How it works

1. A user registers and logs in to receive access and refresh tokens.
2. The user uploads one or more PDF files using the authenticated API.
3. The application stores each PDF, extracts and splits its text, and indexes
   the chunks in Chroma with user and document metadata.
4. When a user sends a chat message, the agent retrieves relevant chunks for
   that user and generates a response with Groq.
5. Chat messages and document metadata are stored in PostgreSQL.

## Requirements

- Python 3.14 or newer
- [`uv`](https://docs.astral.sh/uv/)
- A PostgreSQL database
- A [Groq API key](https://console.groq.com/keys)

## Run locally

Clone the repository and enter its directory:

```bash
git clone https://github.com/W-lakhi-W/agentic_rag.git
cd agentic_rag
```

Create a local `.env` file:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/agentic_rag
SECRET_KEY=replace_with_a_long_random_secret
GROQ_API_KEY=your_groq_api_key
FRONTEND_URL=http://localhost:5173
```

`DATABASE_URL` must point to a PostgreSQL database. The application accepts
`postgres://` and `postgresql://` URLs and configures the Psycopg driver.
`SECRET_KEY` should be a long, random value; never commit real credentials.

Install the locked dependencies and run the development server:

```bash
uv sync --locked
uv run uvicorn main:app --reload
```

The API is available at `http://localhost:8000`. Interactive API
documentation is available at `http://localhost:8000/docs`; the OpenAPI
schema is at `http://localhost:8000/openapi.json`.

The database tables are created at application startup. For production schema
changes, use a migration workflow rather than relying on automatic table
creation.

## API

All endpoints under `/api` require an access token unless stated otherwise.
Send it in the request header:

```http
Authorization: Bearer <access_token>
```

### Health

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | No | Render health check |

### Authentication

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | No | Create an account |
| `POST` | `/auth/login` | No | Log in and receive tokens |
| `POST` | `/auth/refresh` | No | Exchange a refresh token for an access token |
| `GET` | `/auth/get_user` | Yes | Get the authenticated user |

Registration request:

```json
{
  "username": "jane",
  "email": "jane@example.com",
  "password": "choose-a-password"
}
```

Login request:

```json
{
  "username": "jane",
  "password": "choose-a-password"
}
```

The login response contains `access_token`, `refresh_token`, and `token_type`.
Refresh request:

```json
{
  "refresh_token": "<refresh_token>"
}
```

### Documents and chats

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/ingest` | Yes | Upload and index PDF files (`files` multipart field) |
| `GET` | `/api/documents` | Yes | List the current user's documents |
| `GET` | `/api/documents/{document_id}` | Yes | Download a PDF |
| `DELETE` | `/api/documents/{document_id}` | Yes | Delete a PDF and its indexed chunks |
| `POST` | `/api/chat?title={title}` | Yes | Create a chat |
| `GET` | `/api/chats` | Yes | List the current user's chats |
| `GET` | `/api/chat/{chat_id}` | Yes | Get a chat's messages |
| `POST` | `/api/chat/{chat_id}` | Yes | Send a message |
| `DELETE` | `/api/chat/{chat_id}` | Yes | Delete a chat |

The upload endpoint accepts up to five PDFs per request, with a 10 MB limit
per file.

## Example requests

Set the API URL and log in:

```bash
API_URL=http://localhost:8000

curl -X POST "$API_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"jane","password":"choose-a-password"}'
```

Use the returned access token to upload a PDF:

```bash
curl -X POST "$API_URL/api/ingest" \
  -H "Authorization: Bearer <access_token>" \
  -F "files=@./document.pdf"
```

Create a chat and send a message:

```bash
curl -X POST "$API_URL/api/chat?title=Document%20questions" \
  -H "Authorization: Bearer <access_token>"

curl -X POST "$API_URL/api/chat/1" \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"message":"Summarize the main points."}'
```

## Configuration

| Variable | Required | Description |
| --- | --- | --- |
| `DATABASE_URL` | Yes | PostgreSQL connection URL |
| `SECRET_KEY` | Yes | Secret used to sign JWTs |
| `GROQ_API_KEY` | Yes | API key used by the chat model |
| `FRONTEND_URL` | No | Additional allowed frontend origin for CORS |
| `CHROMA_PERSIST_DIRECTORY` | No | Chroma data directory; defaults to `./chroma_db` |
| `UPLOAD_DIR` | No | PDF storage directory; defaults to `storage/uploads` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | Access-token lifetime; defaults to 30 minutes |

The API allows localhost development origins and Vercel deployment origins.
Set `FRONTEND_URL` to the exact deployed frontend origin when deploying.

## Deploy on Render

The repository includes a [`render.yaml`](./render.yaml) Blueprint and a
[`Dockerfile`](./Dockerfile). The Blueprint defines the backend web service,
health check, and required environment variables.

1. Create or select a Render PostgreSQL database.
2. Create a Render Blueprint from this repository, or configure a Docker web
   service with the repository root as its root directory.
3. Set `DATABASE_URL` to the database's internal connection URL and provide a
   valid `GROQ_API_KEY`.
4. Set `FRONTEND_URL` to the deployed frontend origin, such as
   `https://your-frontend.vercel.app`.
5. Let Render generate `SECRET_KEY` or set your own strong random value.
6. Deploy and verify `https://<your-service>.onrender.com/health` returns
   `{"status":"ok"}`.

### Persistent storage

The current application stores original PDFs and the Chroma index on the local
filesystem. A container's local filesystem is not durable across all Render
restarts or deployments. Configure persistent storage for both paths, or
migrate uploaded files and vector data to durable managed storage before using
the service for data that must be retained. The Blueprint sets the paths to
`/var/data/uploads` and `/var/data/chroma_db`; ensure the Render service has a
persistent disk mounted at `/var/data`.

FastEmbed downloads its embedding model the first time it is initialized. Plan
for the initial model download during deployment or first startup.

## Deploy the frontend on Vercel

This repository contains the backend only. Deploy the separate frontend
repository as its own Vercel project and set the following frontend build
environment variable:

```env
VITE_API_URL=https://<your-service>.onrender.com
```

Set it for Production and Preview environments, then redeploy the frontend
after changing the value. The Vercel app should use the API paths documented
above.

## Security notes

- Keep `.env`, database URLs, API keys, and signing secrets out of Git.
- Use HTTPS for deployed frontend and backend traffic.
- Use a unique, high-entropy `SECRET_KEY` in each environment.
- Store refresh tokens securely in the frontend and handle token expiration.
- The API scopes chat and document operations to the authenticated user.
- Configure persistent, access-controlled storage for user-uploaded PDFs and
  vector data.

## License

No license is currently specified. Unless a license is added to this
repository, all rights remain with the copyright holder.
