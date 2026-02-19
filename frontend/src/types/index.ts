export interface Chat {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ContentBlock {
  type: "text" | "chart" | "table" | "file" | "tool_call" | "error" | "image";
  // text
  content?: string;
  // chart
  plotly_json?: string;
  // table
  columns?: string[];
  rows?: unknown[][];
  row_count?: number;
  // file
  file_id?: string;
  filename?: string;
  size_bytes?: number;
  // tool_call
  tool?: string;
  input?: string;
  output?: string;
  status?: "ok" | "error";
  // image
  data?: string;
  format?: string;
  // error
  // (content is used)
}

export interface Message {
  id: string;
  chat_id: string;
  role: "user" | "assistant";
  text_content: string | null;
  content_blocks: ContentBlock[];
  attached_file_ids: string[];
  created_at: string;
}

export interface UploadedFile {
  id: string;
  original_name: string;
  mime_type: string | null;
  size_bytes: number;
  chat_id: string | null;
  created_at: string;
}

export interface AppSettings {
  llm_base_url: string;
  llm_api_key: string;
  llm_model: string;
  llm_temperature: number;
  llm_max_tokens: number;
  clickhouse_host: string;
  clickhouse_port: number;
  clickhouse_user: string;
  clickhouse_password: string;
  clickhouse_db: string;
}

// SSE event types
export type SSEEvent =
  | { type: "message_id"; message_id: string }
  | { type: "text_chunk"; content: string }
  | { type: "tool_start"; tool: string; input: string }
  | { type: "tool_result"; tool: string; status: string; error?: string }
  | { type: "content_block"; block: ContentBlock }
  | { type: "done"; message_id: string }
  | { type: "error"; content: string };
