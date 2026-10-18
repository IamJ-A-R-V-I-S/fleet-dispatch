from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Fleet Dispatch API"
    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://fleet:local_dev_only_change_me@localhost:5432/fleet"
    redis_url: str = "redis://localhost:6379/0"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
