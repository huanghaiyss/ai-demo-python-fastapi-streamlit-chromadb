from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "工业设备智能知识库"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.deepseek.com"
    llm_model: str = "deepseek-chat"
    embedding_model: str = "intfloat/multilingual-e5-small"
    chroma_path: str = "./data/chroma"
    collection_name: str = "industrial_maintenance"
    chunk_size: int = 700
    chunk_overlap: int = 120
    top_k: int = 4
    api_url: str = "http://localhost:8000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def chroma_dir(self) -> Path:
        return Path(self.chroma_path).expanduser().resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()

