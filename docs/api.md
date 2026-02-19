# API Reference

Base URL: `http://localhost:3000/api` (via nginx proxy)
Direct backend: `http://localhost:8000/api`
Swagger UI: `http://localhost:8000/docs`

---

## Chats

### `GET /chats`
List all chats, ordered by `updated_at` desc.

**Response:** `Chat[]`
```json
[{"id": "uuid", "title": "My Analysis", "created_at": "...", "updated_at": "..."}]
```

### `POST /chats`
Create a new chat.

**Body:** `{"title": "New Chat"}`
**Response:** `Chat` (201)

### `GET /chats/{chat_id}`
Get a single chat.

### `PATCH /chats/{chat_id}`
Rename a chat.

**Body:** `{"title": "New title"}`

### `DELETE /chats/{chat_id}`
Delete chat and all its messages. Also terminates the REPL kernel for this chat.

---

## Messages

### `GET /chats/{chat_id}/messages`
Get message history for a chat.

**Query:** `?limit=100`
**Response:** `Message[]`

```json
[{
  "id": "uuid",
  "chat_id": "uuid",
  "role": "user|assistant",
  "text_content": "...",
  "content_blocks": [...],
  "attached_file_ids": ["uuid"],
  "created_at": "..."
}]
```

### `POST /chats/{chat_id}/messages/stream`
Send a message and stream the assistant response.

**Body:**
```json
{
  "content": "Analyze the uploaded file and show a chart",
  "attached_file_ids": ["uuid1"]
}
```

**Response:** `text/event-stream`

SSE events:
```
data: {"type": "message_id", "message_id": "uuid"}

data: {"type": "text_chunk", "content": "Here is the "}

data: {"type": "tool_start", "tool": "execute_python", "input": "import pandas..."}

data: {"type": "tool_result", "tool": "execute_python", "status": "ok"}

data: {"type": "content_block", "block": {"type": "chart", "plotly_json": "..."}}

data: {"type": "content_block", "block": {"type": "table", "columns": [], "rows": []}}

data: {"type": "content_block", "block": {"type": "file", "file_id": "uuid", "filename": "report.csv", "size_bytes": 1024}}

data: {"type": "done", "message_id": "uuid"}

data: {"type": "error", "content": "LLM unavailable"}
```

---

## Files

### `POST /files/upload`
Upload a file (multipart/form-data).

**Form fields:**
- `file` — the file
- `chat_id` (optional) — associate with a chat

**Response:** `UploadedFile` (201)
```json
{
  "id": "uuid",
  "original_name": "sales.csv",
  "mime_type": "text/csv",
  "size_bytes": 102400,
  "chat_id": "uuid",
  "created_at": "..."
}
```

### `GET /files`
List files. Query: `?chat_id=uuid`

### `GET /files/{file_id}/download`
Download a file. Returns binary with `Content-Disposition: attachment`.

---

## Settings

### `GET /settings`
Get current editable settings.

**Response:**
```json
{
  "llm_base_url": "http://host.docker.internal:11434/v1",
  "llm_api_key": "ollama",
  "llm_model": "qwen2.5-coder:32b",
  "llm_temperature": 0.1,
  "llm_max_tokens": 4096,
  "clickhouse_host": "clickhouse",
  "clickhouse_port": 8123,
  "clickhouse_user": "analytics",
  "clickhouse_password": "analytics",
  "clickhouse_db": "analytics"
}
```

### `PUT /settings`
Update settings. Only provided fields are updated. Settings take effect on the next request.

**Body:** (any subset of the above fields)

---

## Health

### `GET /health`
Returns `{"status": "ok"}`.

---

## REPL Service API (internal, port 8001)

> Accessed only by the backend. Requires `X-REPL-Secret` header.

### `POST /kernels`
Get or create a Jupyter kernel for a chat session.

**Body:** `{"chat_id": "uuid"}`
**Response:** `{"kernel_id": "...", "status": "idle"}`

### `POST /execute`
Execute Python code.

**Body:**
```json
{
  "kernel_id": "...",
  "code": "import pandas as pd\nprint(pd.DataFrame({'x': [1,2,3]}).to_json(orient='records'))",
  "timeout": 120
}
```

**Response:**
```json
{
  "status": "ok",
  "stdout": "...",
  "stderr": "",
  "outputs": [{"type": "text/plain", "data": "..."}],
  "execution_count": 5,
  "duration_ms": 312
}
```

### `POST /kernels/{kernel_id}/restart`
Restart a kernel (clears all state).

### `DELETE /kernels/{kernel_id}`
Terminate a kernel.
