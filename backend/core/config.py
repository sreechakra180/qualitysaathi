from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "QualitySaathi AI"
    VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/qualitysaathi.db"

    # File storage
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    PASSPORT_DIR: str = str(BASE_DIR / "passports")

    # AI Models
    DETECTOR: str = "patchcore"   # "patchcore" (CNN features, ~0.5 s/image on CPU) or "knn" (lightweight)
    PATCHCORE_MODEL_PATH: str = str(BASE_DIR / "ai" / "models" / "patchcore_textile.npz")
    PATCHCORE_WEIGHTS_PATH: str = str(BASE_DIR / "ai" / "models" / "backbones" / "wide_resnet50_2-95faca4d.pth")
    NOMINAL_MODEL_PATH: str = str(BASE_DIR / "ai" / "models" / "nominal_textile.npz")
    YOLO_MODEL_PATH: str = str(BASE_DIR / "ai" / "models" / "yolo_defects.pt")

    # QR / Passport
    BASE_URL: str = "http://localhost:8050"
    # HMAC key for passport tamper-evidence. If unset, a random key is generated once and
    # persisted to backend/.passport_secret (never committed, never hardcoded).
    PASSPORT_SECRET: str = ""

    # Agent settings
    AGENT_MAX_TOKENS: int = 1024

    class Config:
        env_file = ".env"


settings = Settings()

if not settings.PASSPORT_SECRET:
    _secret_file = BASE_DIR / ".passport_secret"
    if not _secret_file.exists():
        import secrets
        _secret_file.write_text(secrets.token_hex(32))
    settings.PASSPORT_SECRET = _secret_file.read_text().strip()
