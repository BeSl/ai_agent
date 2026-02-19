from pydantic import BaseModel


class SettingsResponse(BaseModel):
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    llm_temperature: float
    llm_max_tokens: int
    clickhouse_host: str
    clickhouse_port: int
    clickhouse_user: str
    clickhouse_password: str
    clickhouse_db: str


class SettingsUpdate(BaseModel):
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None
    llm_temperature: float | None = None
    llm_max_tokens: int | None = None
    clickhouse_host: str | None = None
    clickhouse_port: int | None = None
    clickhouse_user: str | None = None
    clickhouse_password: str | None = None
    clickhouse_db: str | None = None
