import { useState } from "react";

interface Props {
  columns: string[];
  rows: unknown[][];
  rowCount?: number;
}

const PAGE_SIZE = 50;

export function TableRenderer({ columns, rows, rowCount }: Props) {
  const [page, setPage] = useState(0);
  const pageRows = rows.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
  const totalPages = Math.ceil(rows.length / PAGE_SIZE);

  return (
    <div className="overflow-auto rounded border border-gray-700 text-xs">
      <table className="min-w-full divide-y divide-gray-700">
        <thead className="bg-gray-800 sticky top-0">
          <tr>
            {columns.map((col) => (
              <th
                key={col}
                className="px-3 py-2 text-left text-gray-300 font-medium whitespace-nowrap"
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-800">
          {pageRows.map((row, ri) => (
            <tr key={ri} className="hover:bg-gray-800/50">
              {(row as unknown[]).map((cell, ci) => (
                <td key={ci} className="px-3 py-1.5 text-gray-300 whitespace-nowrap max-w-xs truncate">
                  {String(cell ?? "")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="px-3 py-2 bg-gray-800 flex items-center justify-between text-gray-400">
        <span>
          {rowCount !== undefined && rowCount > rows.length
            ? `Showing ${rows.length} of ${rowCount} rows`
            : `${rows.length} rows`}
        </span>
        {totalPages > 1 && (
          <div className="flex gap-2">
            <button
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0}
              className="px-2 py-0.5 rounded bg-gray-700 disabled:opacity-40 hover:bg-gray-600"
            >
              &laquo;
            </button>
            <span>
              {page + 1} / {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              disabled={page >= totalPages - 1}
              className="px-2 py-0.5 rounded bg-gray-700 disabled:opacity-40 hover:bg-gray-600"
            >
              &raquo;
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
