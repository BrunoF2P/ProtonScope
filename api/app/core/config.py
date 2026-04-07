import os


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Public Reports API")
    APP_VERSION: str = os.getenv("APP_VERSION", "0.2.0")
    APP_DESCRIPTION: str = os.getenv(
        "APP_DESCRIPTION", "Public analytics API for Linux gaming reports"
    )
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://reports:reports@localhost:5432/reports"
    )
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")
    CACHE_TTL_SECONDS: int = int(os.getenv("CACHE_TTL_SECONDS", "60"))


settings = Settings()
