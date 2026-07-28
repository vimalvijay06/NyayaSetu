"""
NyayaSetu AI Service — Core Configuration
==========================================
Application settings loaded from environment variables / .env file.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ----------------------------------------------------------
    # Service
    # ----------------------------------------------------------
    SERVICE_NAME: str = "nyayasetu-ai-service"
    SERVICE_PORT: int = 8000
    DEBUG: bool = False
    LOG_LEVEL: str = "info"

    # ----------------------------------------------------------
    # LLM
    # ----------------------------------------------------------
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    GEMINI_ENABLED: bool = True
    GEMINI_TIMEOUT_SECONDS: int = 30
    GEMINI_MAX_RETRIES: int = 5
    GEMINI_RETRY_BASE_DELAY: float = 2.0
    GEMINI_TEMPERATURE: float = 0.1

    AGENT1_GEMINI_ENABLED: bool = True
    AGENT2_GEMINI_ENABLED: bool = True
    AGENT3_GEMINI_EXPLANATION_ENABLED: bool = True


    # ----------------------------------------------------------
    # Database
    # ----------------------------------------------------------
    DATABASE_URL: str = "postgresql://nyayasetu_user:password@localhost:5432/nyayasetu"

    # ----------------------------------------------------------
    # Case Data Provider
    # "mock" during development. Future: "ecourts" etc.
    # ----------------------------------------------------------
    CASE_DATA_PROVIDER: str = "mock"

    # ----------------------------------------------------------
    # Storage
    # ----------------------------------------------------------
    STORAGE_PATH: str = "../storage"

    # ----------------------------------------------------------
    # Communication Provider
    # ----------------------------------------------------------
    TELEPHONY_PROVIDER: str = "mock"
    TELEPHONY_API_KEY: str = ""
    TELEPHONY_API_SECRET: str = ""
    SMS_SENDER_ID: str = ""

    # ----------------------------------------------------------
    # Speech
    # ----------------------------------------------------------
    STT_PROVIDER: str = "mock"
    STT_API_KEY: str = ""
    TTS_PROVIDER: str = "mock"
    TTS_API_KEY: str = ""

    # ----------------------------------------------------------
    # OCR
    # ----------------------------------------------------------
    TESSERACT_CMD: str = ""


    # ----------------------------------------------------------
    # Vector Database (future)
    # ----------------------------------------------------------
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001


# Singleton settings instance
settings = Settings()
