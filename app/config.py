import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    db_path: str = os.getenv("RSSRO_DB_PATH", "./rssro.db")
    api_host: str = os.getenv("RSSRO_API_HOST", "127.0.0.1")
    api_port: int = int(os.getenv("RSSRO_API_PORT", "8000"))
    api_base_url: str = os.getenv("RSSRO_API_BASE_URL", "http://127.0.0.1:8000")
    log_level: str = os.getenv("RSSRO_LOG_LEVEL", "DEBUG")


settings = Settings()
