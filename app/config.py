from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: str
    valkey_url: str = "redis://localhost:6379/0"
    model: str = "gpt-4o-mini"

    class Config:
        env_file = ".env"


settings = Settings()
