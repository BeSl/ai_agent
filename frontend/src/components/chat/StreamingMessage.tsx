import { ContentBlock } from "../../types";
import { TextRenderer } from "../renderers/TextRenderer";
import { ChartRenderer } from "../renderers/ChartRenderer";
import { TableRenderer } from "../renderers/TableRenderer";
import { FileRenderer } from "../renderers/FileRenderer";
import { Loader2, Code2 } from "lucide-react";

interface StreamingState {
  id: string;
  textChunks: string[];
  contentBlocks: ContentBlock[];
  toolStatus: { tool: string; status: "running" | "done" | "error" } | null;
  done: boolean;
}

export function StreamingMessage({ state }: { state: StreamingState }) {
  const text = state.textChunks.join("");

  return (
    <div className="flex gap-3 px-4 py-3">
      <div className="w-8 h-8 rounded-full shrink-0 flex items-center justify-center text-xs font-bold bg-purple-700 text-white">
        AI
      </div>
      <div className="max-w-[85%] rounded-2xl px-4 py-3 bg-gray-800/70 border border-gray-700/50">
        {/* Tool status badge */}
        {state.toolStatus && (
          <div className="mb-2 flex items-center gap-2 text-xs text-gray-400">
            {state.toolStatus.status === "running" ? (
              <Loader2 size={12} className="animate-spin text-blue-400" />
            ) : (
              <Code2 size={12} className="text-green-400" />
            )}
            <span>
              {state.toolStatus.status === "running" ? "Running" : "Finished"}{" "}
              <span className="font-mono text-blue-300">{state.toolStatus.tool}</span>
            </span>
          </div>
        )}

        {/* Streaming text */}
        {text && <TextRenderer content={text} />}

        {/* Content blocks produced so far */}
        {state.contentBlocks.map((block, idx) => {
          if (block.type === "chart" && block.plotly_json) {
            return (
              <div key={idx} className="mt-2">
                <ChartRenderer plotlyJson={block.plotly_json} />
              </div>
            );
          }
          if (block.type === "table" && block.columns && block.rows) {
            return (
              <div key={idx} className="mt-2">
                <TableRenderer
                  columns={block.columns}
                  rows={block.rows}
                  rowCount={block.row_count}
                />
              </div>
            );
          }
          if (block.type === "file" && block.file_id) {
            return (
              <div key={idx} className="mt-2">
                <FileRenderer
                  fileId={block.file_id}
                  filename={block.filename ?? "file"}
                  sizeBytes={block.size_bytes}
                />
              </div>
            );
          }
          return null;
        })}

        {/* Typing cursor */}
        {!state.done && (
          <span className="inline-block w-2 h-4 bg-gray-400 ml-1 animate-pulse rounded-sm align-middle" />
        )}
      </div>
    </div>
  );
}
