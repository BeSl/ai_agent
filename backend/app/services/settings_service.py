import os
from pathlib import Path

from app.config import Settings

ENV_FILE = Path("/app/.env")

EDITABLE_KEYS = {
    "LLM_BASE_URL",
    "LLM_API_KEY",
    "LLM_MODEL",
    "LLM_TEMPERATURE",
    "LLM_MAX_TOKENS",
    "CLICKHOUSE_HOST",
    "CLICKHOUSE_PORT",
    "CLICKHOUSE_USER",
    "CLICKHOUSE_PASSWORD",
    "CLICKHOUSE_DB",
}


class SettingsService:
    def read_current(self) -> dict:
        from app.config import settings
        return {
            "llm_base_url": settings.llm_base_url,
            "llm_api_key": settings.llm_api_key,
            "llm_model": settings.llm_model,
            "llm_temperature": settings.llm_temperature,
            "llm_max_tokens": settings.llm_max_tokens,
            "clickhouse_host": settings.clickhouse_host,
            "clickhouse_port": settings.clickhouse_port,
            "clickhouse_user": settings.clickhouse_user,
            "clickhouse_password": settings.clickhouse_password,
            "clickhouse_db": settings.clickhouse_db,
        }

    def write_updates(self, updates: dict) -> None:
        """
        Rewrite the .env file updating only editable keys.
        New keys are appended; existing keys are updated in-place.
        """
        # Map from schema name to env var name
        key_map = {
            "llm_base_url": "LLM_BASE_URL",
            "llm_api_key": "LLM_API_KEY",
            "llm_model": "LLM_MODEL",
            "llm_temperature": "LLM_TEMPERATURE",
            "llm_max_tokens": "LLM_MAX_TOKENS",
            "clickhouse_host": "CLICKHOUSE_HOST",
            "clickhouse_port": "CLICKHOUSE_PORT",
            "clickhouse_user": "CLICKHOUSE_USER",
            "clickhouse_password": "CLICKHOUSE_PASSWORD",
            "clickhouse_db": "CLICKHOUSE_DB",
        }
        env_updates = {
            key_map[k]: str(v)
            for k, v in updates.items()
            if k in key_map and v is not None
        }

        # Read existing lines
        if ENV_FILE.exists():
            lines = ENV_FILE.read_text().splitlines()
        else:
            lines = []

        written_keys = set()
        new_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("#") or "=" not in stripped:
                new_lines.append(line)
                continue
            key = stripped.split("=", 1)[0].strip()
            if key in env_updates:
                new_lines.append(f"{key}={env_updates[key]}")
                written_keys.add(key)
            else:
                new_lines.append(line)

        # Append keys not already in file
        for key, value in env_updates.items():
            if key not in written_keys:
                new_lines.append(f"{key}={value}")

        ENV_FILE.write_text("\n".join(new_lines) + "\n")

        # Reload settings in-process
        self._reload()

    def _reload(self):
        import importlib
        import app.config as cfg_module
        # Reload environment variables from file
        from dotenv import load_dotenv
        load_dotenv(ENV_FILE, override=True)
        # Re-instantiate settings
        cfg_module.settings = Settings()


settings_service = SettingsService()
