from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    app_env: str = "development"
    app_host: str = "http://localhost:8000"
    frontend_origin: str = "http://localhost:3000"
    max_upload_mb: int = 25
    storage_dir: str = "./data"
    embedding_dim: int = 384
    ollama_base_url: str = ""
    ollama_model: str = "qwen2.5:3b"
    use_llm: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def data_dir(self) -> Path:
        path = Path(self.storage_dir)
        if not path.is_absolute():
            path = BACKEND_DIR / path
        return path.resolve()

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def pages_dir(self) -> Path:
        return self.data_dir / "pages"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "app.db"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    for path in [settings.data_dir, settings.uploads_dir, settings.pages_dir, settings.chroma_dir]:
        path.mkdir(parents=True, exist_ok=True)
    return settings
