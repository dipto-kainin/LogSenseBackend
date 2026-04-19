from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field(default="development", alias="APP_ENV")
    loglevel: str = Field(default="INFO", alias="LOGLEVEL")
    auth_disabled: bool = Field(default=True, alias="AUTH_DISABLED")

    groq_api_key: str | None = Field(default=None, alias="GROQ_API_KEY")
    groq_review_model: str = Field(default="openai/gpt-oss-120b", alias="GROQ_REVIEW_MODEL")
    groq_summary_model: str = Field(default="llama-3.1-8b-instant", alias="GROQ_SUMMARY_MODEL")
    groq_trigger_model: str = Field(default="openai/gpt-oss-20b", alias="GROQ_TRIGGER_MODEL")

    gateway_host: str = Field(default="0.0.0.0", alias="GATEWAY_HOST")
    gateway_port: int = Field(default=8000, alias="GATEWAY_PORT")
    mcp_server_host: str = Field(default="0.0.0.0", alias="MCP_SERVER_HOST")
    mcp_server_port: int = Field(default=8100, alias="MCP_SERVER_PORT")
    mcp_base_url: str = Field(default="http://localhost:8100", alias="MCP_BASE_URL")

    postgres_dsn: str = Field(
        default="postgresql+asyncpg://logsense:logsense@localhost:5432/logsense",
        alias="POSTGRES_DSN",
    )
    mongo_dsn: str = Field(default="mongodb://localhost:27017", alias="MONGO_DSN")
    mongo_database: str = Field(default="logsense", alias="MONGO_DATABASE")

    max_concurrent_jobs: int = Field(default=5, alias="MAX_CONCURRENT_JOBS")
    queue_capacity: int = Field(default=500, alias="QUEUE_CAPACITY")
    job_ttl_seconds: int = Field(default=600, alias="JOB_TTL_SECONDS")


@lru_cache
def get_settings() -> Settings:
    return Settings()

