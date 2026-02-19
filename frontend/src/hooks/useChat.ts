import { useEffect, useRef } from "react";
import { messagesApi } from "../api/messages";
import { useChatStore } from "../store/chatStore";
import { SSEEvent, UploadedFile } from "../types";

export function useChat(chatId: string | null) {
  const {
    messages,
    streamingMessage,
    isStreaming,
    error,
    setMessages,
    addMessage,
    startStreaming,
    appendTextChunk,
    setToolStatus,
    addContentBlock,
    finishStreaming,
    setStreamError,
    clearError,
  } = useChatStore();

  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!chatId) {
      setMessages([]);
      return;
    }
    messagesApi.list(chatId).then(setMessages).catch(console.error);
  }, [chatId]);

  const sendMessage = async (content: string, attachedFiles: UploadedFile[]) => {
    if (!chatId || isStreaming) return;

    // Optimistically add user message
    const userMsg = {
      id: crypto.randomUUID(),
      chat_id: chatId,
      role: "user" as const,
      text_content: content,
      content_blocks: [{ type: "text" as const, content }],
      attached_file_ids: attachedFiles.map((f) => f.id),
      created_at: new Date().toISOString(),
    };
    addMessage(userMsg);

    abortRef.current = new AbortController();

    try {
      const res = await fetch(`/api/chats/${chatId}/messages/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          content,
          attached_file_ids: attachedFiles.map((f) => f.id),
        }),
        signal: abortRef.current.signal,
      });

      if (!res.ok || !res.body) {
        throw new Error(`Server error: ${res.status}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let messageId = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const raw = line.slice(6).trim();
          if (!raw) continue;

          try {
            const event = JSON.parse(raw) as SSEEvent;

            switch (event.type) {
              case "message_id":
                messageId = event.message_id;
                startStreaming(messageId);
                break;
              case "text_chunk":
                appendTextChunk(event.content);
                break;
              case "tool_start":
                setToolStatus(event.tool, "running");
                break;
              case "tool_result":
                setToolStatus(event.tool, event.status === "ok" ? "done" : "error");
                break;
              case "content_block":
                addContentBlock(event.block);
                break;
              case "done":
                finishStreaming(event.message_id);
                break;
              case "error":
                setStreamError(event.content);
                break;
            }
          } catch {
            // ignore malformed lines
          }
        }
      }
    } catch (err: unknown) {
      if (err instanceof Error && err.name !== "AbortError") {
        setStreamError(err.message);
      }
    }
  };

  const stopStreaming = () => {
    abortRef.current?.abort();
  };

  return { messages, streamingMessage, isStreaming, error, sendMessage, stopStreaming, clearError };
}
