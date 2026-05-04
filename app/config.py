from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:motdepasse@localhost:5432/fil_rouge_2"
    secret_key: str = "changez_cette_cle"
    debug: bool = True
    app_name: str = "Fil Rouge 2 - CRM"
    app_version: str = "1.0.0"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
