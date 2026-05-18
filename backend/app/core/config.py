"""Application configuration."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Database
    database_url: str = "postgresql://postgres:251399@127.0.0.1:5433/chatbranch"
    sql_echo: bool = False

    # Data directories
    data_dir: str = "./data"
    upload_dir: str = "./data/uploads"
    normalized_dir: str = "./data/normalized"
    export_dir: str = "./data/exports"

    # LLM Provider
    llm_base_url: str = "https://integrate.api.nvidia.com/v1"
    llm_api_key: str = ""
    llm_model_chat: str = "minimaxai/minimax-m2.7"
    llm_model_json: str = "minimaxai/minimax-m2.7"
    llm_model_branch: str = "minimaxai/minimax-m2.7"
    llm_max_tokens: int = 8192
    llm_temperature: float = 1.0
    llm_reuse_session: bool = True  # 复用全局会话

    # Embeddings
    default_embedding_dim: int = 1536

    # App config
    app_env: str = "development"
    log_level: str = "INFO"


settings = Settings()
