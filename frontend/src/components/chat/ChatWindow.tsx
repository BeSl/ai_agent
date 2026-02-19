import { useEffect, useRef } from "react";
import { useChat } from "../../hooks/useChat";
import { MessageItem } from "./MessageItem";
import { StreamingMessage } from "./StreamingMessage";
import { MessageInput } from "./MessageInput";
import { AlertCircle, MessageSquare } from "lucide-react";

interface Props {
  chatId: string;
}

export function ChatWindow({ chatId }: Props) {
  const { messages, streamingMessage, isStreaming, error, sendMessage, stopStreaming, clearError } =
    useChat(chatId);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, streamingMessage?.textChunks.length]);

  return (
    <div className="flex flex-col h-full">
      {/* Error banner */}
      {error && (
        <div className="flex items-center gap-2 px-4 py-2 bg-red-900/40 border-b border-red-700/50 text-red-300 text-sm">
          <AlertCircle size={14} />
          <span>{error}</span>
          <button
            onClick={clearError}
            className="ml-auto text-red-400 hover:text-red-200"
          >
            ✕
          </button>
        </div>
      )}

      {/* Messages list */}
      <div className="flex-1 overflow-y-auto py-2">
        {messages.length === 0 && !streamingMessage && (
          <div className="flex flex-col items-center justify-center h-full text-gray-500">
            <MessageSquare size={40} className="mb-3 opacity-40" />
            <p className="text-sm">Send a message to start the analysis</p>
            <p className="text-xs mt-1 opacity-70">
              You can attach CSV, Excel, JSON, Parquet files
            </p>
          </div>
        )}

        {messages.map((msg) => (
          <MessageItem key={msg.id} message={msg} />
        ))}

        {streamingMessage && <StreamingMessage state={streamingMessage} />}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <MessageInput
        chatId={chatId}
        isStreaming={isStreaming}
        onSend={sendMessage}
        onStop={stopStreaming}
      />
    </div>
  );
}
