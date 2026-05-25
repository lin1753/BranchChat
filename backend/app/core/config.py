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

    # Model configuration — three-tier split for different use cases
    llm_model_chat: str = "minimaxai/minimax-m2.7"
    llm_model_json: str = "minimaxai/minimax-m2.7"
    llm_model_branch: str = "minimaxai/minimax-m2.7"

    # Token limits
    llm_max_tokens: int = 8192

    # Temperature per scenario
    # - json/scenario: precise extraction, lower temperature for consistency
    # - chat/general: balanced
    # - branch/branch_chat: creative but persona-consistent
    llm_temperature: float = 1.0
    llm_temperature_json: float = 0.3  # Snapshot, session judge, topic segment
    llm_temperature_chat: float = 0.7  # General chat
    llm_temperature_branch: float = 0.8  # Branch reply — slightly higher for naturalness
    llm_temperature_diff: float = 0.5  # Diff analysis — moderate for structured output

    # Top-p per scenario
    # Lower top-p = more focused/deterministic, higher = more diverse
    llm_top_p_json: float = 0.90  # Narrower sampling for structured extraction
    llm_top_p_chat: float = 0.95  # Balanced for chat
    llm_top_p_branch: float = 0.92  # Slightly focused for persona consistency
    llm_top_p_diff: float = 0.90  # Narrow for structured analysis

    # Max tokens per scenario
    llm_max_tokens_json: int = 4096  # Snapshot/structure output is large
    llm_max_tokens_chat: int = 2048
    llm_max_tokens_branch: int = 1024  # Branch replies are short (multi-message)
    llm_max_tokens_diff: int = 4096

    llm_reuse_session: bool = True

    # Embeddings
    default_embedding_dim: int = 1536

    # App config
    app_env: str = "development"
    log_level: str = "INFO"


settings = Settings()