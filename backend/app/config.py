from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Video RAG Comparator"
    cors_origins: str = "http://localhost:3000"
    # OpenAI config (optional if using Gemini)
    openai_api_key: str | None = None
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # Gemini config (free alternative)
    gemini_api_key: str | None = None
    gemini_chat_model: str = "gemini-1.5-flash"
    # Embedding config
    embedding_provider: str = "local"
    local_embedding_model: str = "BAAI/bge-small-en-v1.5"
    chroma_dir: str = "./data/chroma"
    collection_name: str = "video_chunks"
    whisper_model: str = "whisper-1"
    download_dir: str = "./data/downloads"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def chroma_path(self) -> Path:
        return Path(self.chroma_dir)

    @property
    def downloads_path(self) -> Path:
        return Path(self.download_dir)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    settings.downloads_path.mkdir(parents=True, exist_ok=True)
    return settings
