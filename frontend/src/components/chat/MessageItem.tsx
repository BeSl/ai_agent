import { ContentBlock, Message } from "../../types";
import { TextRenderer } from "../renderers/TextRenderer";
import { ChartRenderer } from "../renderers/ChartRenderer";
import { TableRenderer } from "../renderers/TableRenderer";
import { FileRenderer } from "../renderers/FileRenderer";
import { AlertCircle, Code2 } from "lucide-react";
import clsx from "clsx";

function renderBlock(block: ContentBlock, idx: number) {
  switch (block.type) {
    case "text":
      return block.content ? (
        <TextRenderer key={idx} content={block.content} />
      ) : null;

    case "chart":
      return block.plotly_json ? (
        <div key={idx} className="mt-2">
          <ChartRenderer plotlyJson={block.plotly_json} />
        </div>
      ) : null;

    case "table":
      return block.columns && block.rows ? (
        <div key={idx} className="mt-2">
          <TableRenderer
            columns={block.columns}
            rows={block.rows}
            rowCount={block.row_count}
          />
        </div>
      ) : null;

    case "file":
      return block.file_id ? (
        <div key={idx} className="mt-2">
          <FileRenderer
            fileId={block.file_id}
            filename={block.filename || "file"}
            sizeBytes={block.size_bytes}
          />
        </div>
      ) : null;

    case "tool_call":
      return (
        <div key={idx} className="mt-1 text-xs text-gray-500 flex items-center gap-1">
          <Code2 size={12} />
          <span>Used tool: {block.tool}</span>
        </div>
      );

    case "error":
      return (
        <div
          key={idx}
          className="mt-2 p-2 rounded bg-red-900/30 border border-red-700/50 text-red-300 text-sm flex gap-2"
        >
          <AlertCircle size={14} className="mt-0.5 shrink-0" />
          <span>{block.content}</span>
        </div>
      );

    case "image":
      return block.data ? (
        <img
          key={idx}
          src={`data:image/png;base64,${block.data}`}
          alt="Output"
          className="mt-2 max-w-full rounded"
        />
      ) : null;

    default:
      return null;
  }
}

interface Props {
  message: Message;
  attachedFileNames?: Record<string, string>;
}

export function MessageItem({ message, attachedFileNames }: Props) {
  const isUser = message.role === "user";

  return (
    <div
      className={clsx(
        "flex gap-3 px-4 py-3",
        isUser ? "flex-row-reverse" : "flex-row"
      )}
    >
      {/* Avatar */}
      <div
        className={clsx(
          "w-8 h-8 rounded-full shrink-0 flex items-center justify-center text-xs font-bold",
          isUser ? "bg-blue-600 text-white" : "bg-purple-700 text-white"
        )}
      >
        {isUser ? "U" : "AI"}
      </div>

      {/* Bubble */}
      <div
        className={clsx(
          "max-w-[85%] rounded-2xl px-4 py-3",
          isUser
            ? "bg-blue-600/20 border border-blue-600/30"
            : "bg-gray-800/70 border border-gray-700/50"
        )}
      >
        {message.content_blocks.map((block, idx) => renderBlock(block, idx))}

        {/* Attached file chips for user messages */}
        {isUser && message.attached_file_ids.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1">
            {message.attached_file_ids.map((fid) => (
              <span
                key={fid}
                className="px-2 py-0.5 rounded bg-blue-900/40 text-blue-300 text-xs"
              >
                {attachedFileNames?.[fid] || fid}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
