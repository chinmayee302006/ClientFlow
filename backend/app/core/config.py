from functools import lru_cache
import os
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_FALLBACK_JWT_SECRET = "dev-only-insecure-secret-key-change-in-production-32bytes"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    app_name: str = "ClientFlow API"
    app_env: str = "development"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "clientflow"

    jwt_secret_key: str = DEV_FALLBACK_JWT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    mcp_allowed_hosts: str = "127.0.0.1,127.0.0.1:*,localhost,localhost:*,[::1],[::1]:*"
    mcp_allowed_origins: str = "http://127.0.0.1:*,http://localhost:*,http://[::1]:*"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if not value or len(value.strip()) < 16:
            raise ValueError("JWT_SECRET_KEY must be at least 16 characters long.")
        return value.strip()

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.is_production:
            if self.jwt_secret_key == DEV_FALLBACK_JWT_SECRET or len(self.jwt_secret_key) < 32:
                raise ValueError(
                    "In production, JWT_SECRET_KEY must be explicitly set to a strong secret of at least 32 characters."
                )
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env.strip().lower() == "production"

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        origins = [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]
        if origins:
            return origins
        return [] if self.is_production else ["http://localhost:5173"]

    @property
    def mcp_allowed_hosts_list(self) -> list[str]:
        """Build explicit Host header allowlist for MCP DNS rebinding protection."""
        hosts = [host.strip() for host in self.mcp_allowed_hosts.split(",") if host.strip()]

        # Automatically include Render's external hostname when deployed on Render.
        render_host = os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip()
        if render_host and render_host not in hosts:
            hosts.append(render_host)

        # Allow in-process ASGI test client host only outside production.
        if not self.is_production and "testserver" not in hosts:
            hosts.append("testserver")

        return hosts

    @property
    def mcp_allowed_origins_list(self) -> list[str]:
        """Build explicit Origin header allowlist for MCP DNS rebinding protection."""
        origins = [
            origin.strip().rstrip("/")
            for origin in self.mcp_allowed_origins.split(",")
            if origin.strip()
        ]
        for cors_origin in self.cors_origins_list:
            if cors_origin not in origins:
                origins.append(cors_origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
