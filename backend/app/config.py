from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://analytics:analytics@postgres:5432/analytics"

    clickhouse_host: str = "clickhouse"
    clickhouse_port: int = 8123
    clickhouse_user: str = "analytics"
    clickhouse_password: str = "analytics"
    clickhouse_db: str = "analytics"

    repl_service_url: str = "http://repl:8001"
    repl_secret: str = "changeme"

    llm_base_url: str = "http://host.docker.internal:11434/v1"
    llm_api_key: str = "ollama"
    llm_model: str = "qwen2.5-coder:32b"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 4096

    upload_dir: str = "/app/uploads"
    workspace_dir: str = "/app/workspace"


settings = Settings()
