from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="APP_", extra="ignore", case_sensitive=False
    )

    ai_enabled: bool = False
    ai_api_key: str | None = None
    ai_model: str = "gpt-4.1-mini"

    environment: Literal["local", "test", "provider_sandbox", "production"] = "local"
    database_url: str = "postgresql+psycopg://breakpoint:breakpoint@localhost:55432/breakpoint"
    tenant_slug: str = Field(default="aster-living", pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    development_auth_token: str | None = None
    development_advisor_token: str | None = None
    local_insecure_cookie: bool = False
    allowed_hosts: list[str] = ["localhost", "127.0.0.1", "testserver"]
    simulator_messages_per_minute: int = Field(default=30, ge=1, le=300)
    storage_root: str = ".local/private-objects"
    maximum_document_bytes: int = Field(default=20 * 1024 * 1024, ge=1024)
    website_webhook_secret: str | None = None
    meta_app_secret: str | None = None
    meta_verify_token: str | None = None
    meta_access_token: str | None = None
    meta_phone_number_id: str | None = None
    meta_graph_api_version: str = Field(default="v23.0", pattern=r"^v[0-9]+\.[0-9]+$")
    alert_smtp_host: str | None = None
    alert_smtp_port: int = 587
    alert_smtp_username: str | None = None
    alert_smtp_password: str | None = None
    alert_email_from: str | None = None
    alert_email_to: str | None = None
    google_oauth_client_id: str | None = None
    google_oauth_client_secret: str | None = None
    app_base_url: str | None = None
    oauth_session_hours: int = Field(default=8, ge=1, le=24)
    db_pool_size: int = Field(default=10, ge=1, le=100)
    db_max_overflow: int = Field(default=20, ge=0, le=200)

    @model_validator(mode="after")
    def reject_development_token_in_production(self):
        if self.environment == "production" and (
            self.development_auth_token or self.development_advisor_token
        ):
            raise ValueError("development authentication tokens are forbidden in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

