import { create } from "zustand";
import { Chat, ContentBlock, Message, UploadedFile } from "../types";

interface StreamingMessage {
  id: string;
  textChunks: string[];
  contentBlocks: ContentBlock[];
  toolStatus: { tool: string; status: "running" | "done" | "error" } | null;
  done: boolean;
}

interface ChatStore {
  chats: Chat[];
  activeChatId: string | null;
  messages: Message[];
  streamingMessage: StreamingMessage | null;
  isStreaming: boolean;
  error: string | null;

  setChats: (chats: Chat[]) => void;
  addChat: (chat: Chat) => void;
  removeChat: (id: string) => void;
  updateChatTitle: (id: string, title: string) => void;
  setActiveChatId: (id: string | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;

  // Streaming state
  startStreaming: (messageId: string) => void;
  appendTextChunk: (chunk: string) => void;
  setToolStatus: (tool: string, status: "running" | "done" | "error") => void;
  addContentBlock: (block: ContentBlock) => void;
  finishStreaming: (messageId: string) => void;
  setStreamError: (error: string) => void;
  clearError: () => void;
}

export const useChatStore = create<ChatStore>((set) => ({
  chats: [],
  activeChatId: null,
  messages: [],
  streamingMessage: null,
  isStreaming: false,
  error: null,

  setChats: (chats) => set({ chats }),
  addChat: (chat) => set((s) => ({ chats: [chat, ...s.chats] })),
  removeChat: (id) =>
    set((s) => ({
      chats: s.chats.filter((c) => c.id !== id),
      activeChatId: s.activeChatId === id ? null : s.activeChatId,
      messages: s.activeChatId === id ? [] : s.messages,
    })),
  updateChatTitle: (id, title) =>
    set((s) => ({
      chats: s.chats.map((c) => (c.id === id ? { ...c, title } : c)),
    })),
  setActiveChatId: (id) => set({ activeChatId: id, messages: [], streamingMessage: null }),
  setMessages: (messages) => set({ messages }),
  addMessage: (message) => set((s) => ({ messages: [...s.messages, message] })),

  startStreaming: (messageId) =>
    set({
      isStreaming: true,
      streamingMessage: {
        id: messageId,
        textChunks: [],
        contentBlocks: [],
        toolStatus: null,
        done: false,
      },
      error: null,
    }),

  appendTextChunk: (chunk) =>
    set((s) => {
      if (!s.streamingMessage) return s;
      return {
        streamingMessage: {
          ...s.streamingMessage,
          textChunks: [...s.streamingMessage.textChunks, chunk],
        },
      };
    }),

  setToolStatus: (tool, status) =>
    set((s) => {
      if (!s.streamingMessage) return s;
      return {
        streamingMessage: {
          ...s.streamingMessage,
          toolStatus: { tool, status },
        },
      };
    }),

  addContentBlock: (block) =>
    set((s) => {
      if (!s.streamingMessage) return s;
      return {
        streamingMessage: {
          ...s.streamingMessage,
          contentBlocks: [...s.streamingMessage.contentBlocks, block],
        },
      };
    }),

  finishStreaming: (_messageId) =>
    set((s) => {
      if (!s.streamingMessage) return { isStreaming: false };
      const text = s.streamingMessage.textChunks.join("");
      const completedMessage: Message = {
        id: s.streamingMessage.id,
        chat_id: s.activeChatId || "",
        role: "assistant",
        text_content: text || null,
        content_blocks: [
          ...(text ? [{ type: "text" as const, content: text }] : []),
          ...s.streamingMessage.contentBlocks,
        ],
        attached_file_ids: [],
        created_at: new Date().toISOString(),
      };
      return {
        messages: [...s.messages, completedMessage],
        streamingMessage: null,
        isStreaming: false,
      };
    }),

  setStreamError: (error) =>
    set({ error, isStreaming: false, streamingMessage: null }),

  clearError: () => set({ error: null }),
}));
