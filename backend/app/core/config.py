import os
from typing import List


def _load_dotenv(dotenv_path: str) -> None:
    """Load key=value pairs from a local .env file without overriding existing env vars."""
    if not os.path.exists(dotenv_path):
        return
    with open(dotenv_path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, val)


def _resolve_path(project_root: str, raw_path: str) -> str:
    return raw_path if os.path.isabs(raw_path) else os.path.join(project_root, raw_path)


class Settings:
    PROJECT_NAME: str = "Cloud Server Recommendation System API"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"

    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    PROJECT_ROOT: str = os.path.dirname(BASE_DIR)

    def __init__(self) -> None:
        _load_dotenv(os.path.join(self.PROJECT_ROOT, ".env"))
        self.APP_ENV: str = os.getenv("APP_ENV", "development")
        self.DATA_DIR: str = os.path.join(self.BASE_DIR, "app", "data")
        self.CATALOG_PATH: str = _resolve_path(
            self.PROJECT_ROOT,
            os.getenv("CATALOG_PATH", os.path.join("backend", "app", "data", "server_catalog.json")),
        )
        self.MODELS_DIR: str = _resolve_path(
            self.PROJECT_ROOT,
            os.getenv("MODELS_DIR", os.path.join("backend", "app", "models")),
        )

        raw_origins = os.getenv("CORS_ORIGINS", "")
        if raw_origins.strip():
            self.CORS_ORIGINS: List[str] = [o.strip() for o in raw_origins.split(",") if o.strip()]
        else:
            self.CORS_ORIGINS = [
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:3000",
                "http://127.0.0.1:3000",
            ]


settings = Settings()
