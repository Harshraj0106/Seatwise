from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./dev.db"
    # Comma-separated so it fits in a single env var on hosting dashboards.
    cors_origins: str = "http://localhost:5173"

    # No default on purpose: the app must refuse to start without a real secret.
    # 32 chars is the 256-bit floor RFC 7518 sets for HS256 keys.
    jwt_secret: str = Field(min_length=32)
    jwt_ttl_minutes: int = 60
    bcrypt_rounds: int = 12

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
