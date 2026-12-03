from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DocIntel AI API"
    environment: str = "local"
    log_level: str = "INFO"

    # AWS Configuration
    aws_region: str = "us-east-1"
    s3_bucket_name: str = "doc-intel-local-bucket"
    dynamodb_table_name: str = "doc-intel-local-table"

    # Amazon Bedrock Model IDs
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v2:0"
    bedrock_chat_model_id: str = "anthropic.claude-3-5-haiku-20241022-v1:0"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Returns a cached Settings instance so .env is parsed only once."""
    return Settings()