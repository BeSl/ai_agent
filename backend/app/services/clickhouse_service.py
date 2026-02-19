import json

import clickhouse_connect

from app.config import settings


class ClickHouseService:
    def _get_client(self):
        return clickhouse_connect.get_client(
            host=settings.clickhouse_host,
            port=settings.clickhouse_port,
            username=settings.clickhouse_user,
            password=settings.clickhouse_password,
            database=settings.clickhouse_db,
        )

    def execute_query(self, sql: str, max_rows: int = 10000) -> dict:
        client = self._get_client()
        try:
            result = client.query(sql)
            columns = list(result.column_names)
            rows = [list(row) for row in result.result_rows]
            total = len(rows)
            truncated = False
            if total > max_rows:
                rows = rows[:max_rows]
                truncated = True
            return {
                "columns": columns,
                "rows": rows,
                "row_count": total,
                "truncated": truncated,
            }
        finally:
            client.close()

    def get_tables(self) -> list[dict]:
        client = self._get_client()
        try:
            result = client.query(
                "SELECT database, name, engine FROM system.tables "
                "WHERE database NOT IN ('system', 'information_schema', 'INFORMATION_SCHEMA') "
                "ORDER BY database, name"
            )
            return [
                {"database": row[0], "table": row[1], "engine": row[2]}
                for row in result.result_rows
            ]
        finally:
            client.close()

    def describe_table(self, database: str, table: str) -> list[dict]:
        client = self._get_client()
        try:
            result = client.query(
                f"DESCRIBE TABLE `{database}`.`{table}`"
            )
            return [
                {"name": row[0], "type": row[1], "comment": row[4]}
                for row in result.result_rows
            ]
        finally:
            client.close()

    def get_schema_info(self) -> str:
        tables = self.get_tables()
        if not tables:
            return "No user tables found in ClickHouse."
        lines = ["Available tables in ClickHouse:"]
        for t in tables:
            lines.append(f"  - {t['database']}.{t['table']} ({t['engine']})")
        return "\n".join(lines)


clickhouse_service = ClickHouseService()
