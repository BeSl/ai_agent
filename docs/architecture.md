# Architecture

## Overview

AI Analytics Platform is a chat-based data analytics tool powered by a large language model. The user sends questions in natural language, attaches data files, and receives answers as text, interactive charts, tables, or downloadable files.

## System Diagram

```
Browser (:3000)
    │
    ▼
Frontend (nginx + React)
    │  REST + SSE
    ▼
Backend (FastAPI)
    ├── PostgreSQL      — chat history, uploaded file metadata
    ├── REPL Service    — Jupyter kernels for Python execution
    └── ClickHouse      — analytics database for large datasets

LLM (Ollama / OpenAI-compatible) ← Backend calls via LangChain
```

## Services

| Service | Image / Build | Port (internal) | Purpose |
|---|---|---|---|
| `postgres` | `postgres:16-alpine` | 5432 | Chat & message history, file metadata |
| `clickhouse` | `clickhouse/clickhouse-server:24.3` | 8123, 9000 | Analytics database |
| `repl` | `./repl_service` | 8001 | Jupyter kernel pool for Python REPL |
| `backend` | `./backend` | 8000 | FastAPI REST + SSE API |
| `frontend` | `./frontend` | 80 (→ host 3000) | React chat UI served by nginx |

## Networks

- `backend_net` — postgres, clickhouse, repl, backend
- `frontend_net` — backend, frontend (nginx proxies `/api` → backend:8000)

## Volumes

- `postgres_data` — PostgreSQL data
- `clickhouse_data` — ClickHouse data
- `uploaded_files` — user-uploaded files (backend)
- `shared_files` — shared workspace between backend and REPL; path: `/app/workspace`

## LLM Agent

The backend runs a LangChain ReAct-style agent with three tools:

1. **`execute_python`** — Sends Python code to the REPL service. The code runs in a persistent Jupyter kernel per chat session. Variables and imports survive between requests. The kernel has pandas, numpy, plotly, matplotlib, scikit-learn etc. pre-installed.

2. **`query_clickhouse`** — Executes read-only SQL against ClickHouse via `clickhouse-connect`. Results are returned as JSON (max 10,000 rows).

3. **`read_file`** — Reads a preview of an uploaded file (CSV, Excel, JSON, Parquet) and returns schema info.

## Streaming

LLM responses are streamed to the browser via **Server-Sent Events (SSE)**. The frontend uses `fetch` + `ReadableStream` (not `EventSource`) because SSE requires a POST request with a body.

Event sequence:
```
message_id → text_chunk* → [tool_start → tool_result]* → [content_block]* → done
```

## File Handling

- User uploads: `POST /api/files/upload` → stored in `uploaded_files` volume + copied to `shared_files/uploads` for REPL access.
- REPL-generated files: announced via sentinel `__FILE__:/workspace/{chat_id}/file.csv` in stdout → backend registers the file → returned as a `content_block` of type `file`.
- Download: `GET /api/files/{id}/download` → `StreamingResponse`.

## Settings

The following settings are editable at runtime via `GET/PUT /api/settings`:
- LLM: base URL, API key, model, temperature, max tokens
- ClickHouse: host, port, database, user, password

Settings are persisted to the `.env` file (mounted into the container) and reloaded in-process without restart.

## Database Schema

```
chats(id, title, created_at, updated_at)
messages(id, chat_id→chats, role, text_content, content_blocks JSONB, attached_file_ids JSONB, created_at)
uploaded_files(id, original_name, stored_name, mime_type, size_bytes, storage_path, chat_id→chats, created_at)
```

`content_blocks` is a JSONB array of typed blocks:
- `{"type": "text", "content": "..."}`
- `{"type": "chart", "plotly_json": "..."}`
- `{"type": "table", "columns": [...], "rows": [[...]], "row_count": N}`
- `{"type": "file", "file_id": "...", "filename": "...", "size_bytes": N}`
- `{"type": "error", "content": "..."}`
