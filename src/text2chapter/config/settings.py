"""Application settings with layered configuration resolution."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="T2C_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # AI Provider
    ai_provider: str = "claude"
    anthropic_api_key: SecretStr = SecretStr("")
    claude_model_analysis: str = "claude-sonnet-4-20250514"
    claude_model_generation: str = "claude-sonnet-4-20250514"
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = "gpt-4o"

    # Pipeline
    target_panels_per_chapter: int = 20
    min_panels_per_chapter: int = 12
    max_panels_per_chapter: int = 28
    text_chunk_size: int = 3000
    text_chunk_overlap: int = 200

    # Cost
    max_budget_usd: float = 50.0

    # Output
    default_export_format: str = "markdown"

    # Logging
    log_level: str = "INFO"
    log_file: str | None = None

    @classmethod
    def load(cls, project_dir: Path | None = None) -> Settings:
        """Load settings: defaults -> config.default.toml -> project config -> env vars."""
        import tomli

        overrides: dict = {}

        # Load default config
        default_config = Path(__file__).parent.parent.parent.parent / "config.default.toml"
        if default_config.exists():
            with open(default_config, "rb") as f:
                data = tomli.load(f)
            overrides.update(_flatten_toml(data))

        # Load project config
        if project_dir:
            project_config = project_dir / ".t2c" / "config.toml"
            if project_config.exists():
                with open(project_config, "rb") as f:
                    data = tomli.load(f)
                overrides.update(_flatten_toml(data))

        return cls(**overrides)


def _flatten_toml(data: dict, prefix: str = "") -> dict:
    """Flatten nested TOML sections into flat key-value pairs matching Settings field names."""
    result = {}
    for key, value in data.items():
        if isinstance(value, dict):
            result.update(_flatten_toml(value, prefix=f"{prefix}{key}_" if prefix else ""))
        else:
            full_key = f"{prefix}{key}" if prefix else key
            result[full_key] = value
    return result
