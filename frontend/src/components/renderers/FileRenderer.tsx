import { Download } from "lucide-react";
import { filesApi } from "../../api/files";

interface Props {
  fileId: string;
  filename: string;
  sizeBytes?: number;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function FileRenderer({ fileId, filename, sizeBytes }: Props) {
  return (
    <a
      href={filesApi.downloadUrl(fileId)}
      download={filename}
      className="inline-flex items-center gap-2 px-3 py-2 rounded bg-gray-700 hover:bg-gray-600 text-blue-300 hover:text-blue-200 text-sm transition-colors"
    >
      <Download size={14} />
      <span>{filename}</span>
      {sizeBytes !== undefined && (
        <span className="text-gray-400 text-xs">({formatBytes(sizeBytes)})</span>
      )}
    </a>
  );
}
