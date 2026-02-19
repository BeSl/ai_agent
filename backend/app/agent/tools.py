"""LangChain tools for the data analyst agent."""
import json
import re
from pathlib import Path
from typing import Optional

from langchain_core.tools import tool


def _parse_repl_outputs(result: dict) -> list[dict]:
    """
    Parse REPL execution result into typed content blocks.
    Detects special sentinel markers in stdout:
      __PLOTLY__:<json>
      __TABLE__:<json>
      __COLUMNS__:<list>
      __FILE__:<path>
    """
    blocks = []
    stdout = result.get("stdout", "")
    stderr = result.get("stderr", "")

    plotly_json = None
    table_records = None
    table_columns = None
    file_paths = []
    plain_lines = []

    for line in stdout.splitlines():
        if line.startswith("__PLOTLY__:"):
            plotly_json = line[len("__PLOTLY__:"):]
        elif line.startswith("__TABLE__:"):
            table_records = line[len("__TABLE__:"):]
        elif line.startswith("__COLUMNS__:"):
            # Parse Python list repr
            cols_raw = line[len("__COLUMNS__:"):]
            try:
                table_columns = json.loads(cols_raw.replace("'", '"'))
            except Exception:
                table_columns = [cols_raw]
        elif line.startswith("__FILE__:"):
            file_paths.append(line[len("__FILE__:"):].strip())
        else:
            plain_lines.append(line)

    # Plain text output
    plain_text = "\n".join(plain_lines).strip()
    if plain_text:
        blocks.append({"type": "text", "content": plain_text})

    # Rich outputs from Jupyter (e.g., display() calls)
    for output in result.get("outputs", []):
        if output.get("type") == "application/vnd.plotly.v1+json":
            plotly_json = json.dumps(output.get("data", {}))
        elif output.get("type") == "text/plain" and not plain_text:
            blocks.append({"type": "text", "content": output.get("data", "")})
        elif output.get("type") == "image/png":
            blocks.append({"type": "image", "data": output.get("data", ""), "format": "png"})

    if plotly_json:
        blocks.append({"type": "chart", "plotly_json": plotly_json})

    if table_records:
        try:
            rows_data = json.loads(table_records)
            if isinstance(rows_data, list) and rows_data:
                columns = table_columns or list(rows_data[0].keys())
                rows = [[row.get(c) for c in columns] for row in rows_data]
                blocks.append({
                    "type": "table",
                    "columns": columns,
                    "rows": rows,
                    "row_count": len(rows),
                })
        except Exception:
            pass

    if stderr:
        blocks.append({"type": "error", "content": stderr})

    return blocks, file_paths


def make_tools(chat_id: str, upload_dir: str, workspace_dir: str):
    """
    Factory that creates tool instances with the current chat context injected.
    We use closures instead of class instances because LangChain tools need to be
    simple callables.
    """
    from app.services.repl_service import repl_service
    from app.services.clickhouse_service import clickhouse_service

    @tool
    async def execute_python(code: str) -> str:
        """
        Execute Python code in a persistent Jupyter kernel scoped to this chat session.
        State (variables, imports) is preserved between calls.
        Available libraries: pandas, numpy, plotly, matplotlib, scipy, scikit-learn, clickhouse_connect.
        Uploaded files are in the UPLOADS directory (use the UPLOADS variable).
        Save output files to the WORKSPACE directory (use the WORKSPACE variable).
        For charts: print("__PLOTLY__:" + fig.to_json())
        For tables: print("__TABLE__:" + df.to_json(orient='records'))
        For files: print(f"__FILE__:{WORKSPACE}/filename.csv")
        """
        try:
            result = await repl_service.execute(code=code, chat_id=chat_id)
            blocks, file_paths = _parse_repl_outputs(result)

            # Format result for the LLM to understand
            summary_parts = []
            if result.get("status") == "error":
                summary_parts.append(f"ERROR: {result.get('stderr', 'Unknown error')}")
            else:
                stdout = result.get("stdout", "")
                # Remove sentinel lines from the LLM summary
                clean_lines = [
                    l for l in stdout.splitlines()
                    if not any(l.startswith(s) for s in ["__PLOTLY__:", "__TABLE__:", "__COLUMNS__:", "__FILE__:"])
                ]
                clean_stdout = "\n".join(clean_lines).strip()
                if clean_stdout:
                    summary_parts.append(clean_stdout)
                if any(b["type"] == "chart" for b in blocks):
                    summary_parts.append("[Chart generated and will be displayed to user]")
                if any(b["type"] == "table" for b in blocks):
                    summary_parts.append("[Table generated and will be displayed to user]")
                if file_paths:
                    summary_parts.append(f"[Files generated: {', '.join(file_paths)}]")

            # Attach parsed blocks and file_paths as metadata for agent_service to pick up
            result["_blocks"] = blocks
            result["_file_paths"] = file_paths

            return "\n".join(summary_parts) if summary_parts else "Code executed successfully (no output)."
        except Exception as e:
            return f"REPL execution failed: {e}"

    @tool
    def query_clickhouse(sql: str) -> str:
        """
        Execute a read-only SQL query against ClickHouse analytics database.
        Use for aggregations and analysis of large datasets stored in ClickHouse.
        Always include LIMIT to prevent oversized results (recommended max 10000 rows).
        Returns results as JSON with columns and rows.
        To explore available tables, run: SHOW TABLES
        To see table schema, run: DESCRIBE TABLE database.tablename
        """
        try:
            result = clickhouse_service.execute_query(sql, max_rows=10000)
            truncated_note = ""
            if result.get("truncated"):
                truncated_note = f"\n[Note: Results truncated to 10000 rows out of {result['row_count']} total]"
            return json.dumps({
                "columns": result["columns"],
                "rows": result["rows"][:100],  # LLM gets first 100 rows in context
                "row_count": result["row_count"],
            }) + truncated_note
        except Exception as e:
            return f"ClickHouse query failed: {e}"

    @tool
    def read_file(filename: str, rows: int = 100) -> str:
        """
        Read and preview an uploaded file to understand its structure.
        Supports: CSV, Excel (.xlsx/.xls), JSON, Parquet, TSV.
        Returns first N rows, column names, dtypes, and basic stats.
        The filename should be the original name as provided by the user.
        """
        import os
        from pathlib import Path

        # Search in workspace uploads
        uploads_path = Path(workspace_dir) / "uploads"
        found = None
        for f in uploads_path.glob("*"):
            if f.name == filename or filename in f.name:
                found = f
                break

        if not found:
            return f"File '{filename}' not found. Available files: {[f.name for f in uploads_path.glob('*')]}"

        try:
            import pandas as pd
            ext = found.suffix.lower()
            if ext == ".csv":
                df = pd.read_csv(found, nrows=rows)
            elif ext in (".xlsx", ".xls"):
                df = pd.read_excel(found, nrows=rows)
            elif ext == ".json":
                df = pd.read_json(found).head(rows)
            elif ext == ".parquet":
                df = pd.read_parquet(found).head(rows)
            elif ext == ".tsv":
                df = pd.read_csv(found, sep="\t", nrows=rows)
            else:
                return found.read_text(errors="replace")[:3000]

            info = {
                "filename": found.name,
                "rows_preview": rows,
                "total_columns": len(df.columns),
                "columns": list(df.columns),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "null_counts": df.isnull().sum().to_dict(),
                "sample": df.head(10).to_dict(orient="records"),
            }
            return json.dumps(info, default=str)
        except Exception as e:
            return f"Failed to read file: {e}"

    return [execute_python, query_clickhouse, read_file]
