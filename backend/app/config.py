from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'scam.db').as_posix()}"
    model_path: Path = BACKEND_DIR / "app" / "model" / "scam_model.joblib"
    metrics_path: Path = BACKEND_DIR / "app" / "model" / "metrics.json"
    cors_origins: list[str] = ["http://localhost:5173"]
    max_message_chars: int = 5000


settings = Settings()
