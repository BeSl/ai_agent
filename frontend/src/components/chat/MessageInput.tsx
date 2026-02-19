import { useRef, useState, KeyboardEvent } from "react";
import { useDropzone } from "react-dropzone";
import { Send, Paperclip, X, Loader2 } from "lucide-react";
import { filesApi } from "../../api/files";
import { UploadedFile } from "../../types";

interface Props {
  chatId: string;
  isStreaming: boolean;
  onSend: (content: string, files: UploadedFile[]) => void;
  onStop: () => void;
}

export function MessageInput({ chatId, isStreaming, onSend, onStop }: Props) {
  const [text, setText] = useState("");
  const [attachedFiles, setAttachedFiles] = useState<UploadedFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const { getRootProps, getInputProps, isDragActive, open } = useDropzone({
    noClick: true,
    noKeyboard: true,
    onDrop: async (acceptedFiles) => {
      setUploading(true);
      try {
        const uploaded = await Promise.all(
          acceptedFiles.map((f) => filesApi.upload(f, chatId))
        );
        setAttachedFiles((prev) => [...prev, ...uploaded]);
      } catch (e) {
        console.error("Upload failed", e);
      } finally {
        setUploading(false);
      }
    },
  });

  const removeFile = (id: string) => {
    setAttachedFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const handleSend = () => {
    const trimmed = text.trim();
    if (!trimmed && attachedFiles.length === 0) return;
    onSend(trimmed, attachedFiles);
    setText("");
    setAttachedFiles([]);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div
      {...getRootProps()}
      className={`border-t border-gray-700 p-4 ${isDragActive ? "bg-blue-900/20" : ""}`}
    >
      <input {...getInputProps()} />

      {/* Attached file chips */}
      {attachedFiles.length > 0 && (
        <div className="flex flex-wrap gap-2 mb-2">
          {attachedFiles.map((f) => (
            <div
              key={f.id}
              className="flex items-center gap-1 px-2 py-1 rounded-full bg-gray-700 text-gray-200 text-xs"
            >
              <Paperclip size={10} />
              <span className="max-w-[150px] truncate">{f.original_name}</span>
              <button
                onClick={() => removeFile(f.id)}
                className="ml-1 text-gray-400 hover:text-gray-200"
              >
                <X size={10} />
              </button>
            </div>
          ))}
        </div>
      )}

      <div className="flex items-end gap-2">
        {/* File attach button */}
        <button
          onClick={open}
          disabled={isStreaming}
          className="shrink-0 p-2 rounded-lg text-gray-400 hover:text-gray-200 hover:bg-gray-700 disabled:opacity-40 transition-colors"
          title="Attach file"
        >
          {uploading ? (
            <Loader2 size={18} className="animate-spin" />
          ) : (
            <Paperclip size={18} />
          )}
        </button>

        {/* Textarea */}
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isStreaming}
          placeholder={
            isDragActive
              ? "Drop files here..."
              : "Ask a question... (Shift+Enter for newline)"
          }
          rows={1}
          className="flex-1 bg-gray-800 border border-gray-600 rounded-xl px-4 py-2.5 text-gray-100 placeholder-gray-500 resize-none focus:outline-none focus:border-blue-500 text-sm min-h-[42px] max-h-48 overflow-y-auto disabled:opacity-60"
          style={{ height: "auto" }}
          onInput={(e) => {
            const el = e.currentTarget;
            el.style.height = "auto";
            el.style.height = Math.min(el.scrollHeight, 192) + "px";
          }}
        />

        {/* Send / Stop button */}
        {isStreaming ? (
          <button
            onClick={onStop}
            className="shrink-0 p-2.5 rounded-xl bg-red-600 hover:bg-red-500 text-white transition-colors"
            title="Stop"
          >
            <Loader2 size={18} className="animate-spin" />
          </button>
        ) : (
          <button
            onClick={handleSend}
            disabled={!text.trim() && attachedFiles.length === 0}
            className="shrink-0 p-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            title="Send (Enter)"
          >
            <Send size={18} />
          </button>
        )}
      </div>

      {isDragActive && (
        <div className="mt-2 text-center text-blue-400 text-sm">
          Drop files to attach
        </div>
      )}
    </div>
  );
}
