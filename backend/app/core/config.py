from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Fleet Dispatch API"
    app_env: str = "development"
    api_prefix: str = "/v1"
    database_url: str = "postgresql+asyncpg://fleet:local_dev_only_change_me@localhost:5432/fleet"
    redis_url: str = "redis://localhost:6379/0"
    db_pool_size: int = 5
    db_max_overflow: int = 5
    readiness_timeout_s: float = 2.0
    jwt_signing_key: str = "local_dev_only_jwt_key_change_in_production"
    jwt_access_ttl_minutes: int = 30
    jwt_refresh_ttl_days: int = 30
    otp_ttl_seconds: int = 300
    otp_max_attempts: int = 5
    otp_pepper: str = "local_dev_only_otp_pepper_change_in_production"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
