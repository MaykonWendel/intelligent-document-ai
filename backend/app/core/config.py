from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Aponta para o .env na raiz do projeto
ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    # Banco de dados
    DATABASE_URL: str

    # Redis
    REDIS_URL: str

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60

    # LLM principal (Gemini)
    GEMINI_API_KEY: str = ""
    GEMINI_CHAT_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSION: int = 768

    # Provedores extras (opcional, para comparação entre LLMs)
    GROQ_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    # App
    APP_NAME: str = "Intelligent Document AI"
    APP_VERSION: str = "0.1.0"

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()