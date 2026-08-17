from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_username: str
    db_password: str
    db_hostname: str = "localhost"
    db_port: str = "5432"
    db_name: str

    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Email configuration.
    # NovaCart uses Brevo's HTTPS Transactional Email API, so it does not
    # depend on direct SMTP connectivity from the application server.
    email_provider: str = "brevo"
    brevo_api_key: str = ""
    email_from: str = ""
    email_from_name: str = "NovaCart"
    frontend_base_url: str = "http://localhost:8000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
