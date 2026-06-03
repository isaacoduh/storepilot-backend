from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "StorePilot Backend"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_debug: bool = True
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://storepilot:storepilot@db:5432/storepilot"
    alembic_database_url: str = "postgresql+psycopg://storepilot:storepilot@db:5432/storepilot"
    cors_allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_success_url: str = "http://localhost:3000/orders/{order_number}?email={customer_email}"
    stripe_cancel_url: str = "http://localhost:3000/cart"
    stripe_checkout_expires_minutes: int = 30

    auth_secret_key: str = "dev-change-me"
    auth_algorithm: str = "HS256"
    auth_access_token_expire_minutes: int = 60


settings = Settings()
