from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ResQCorridor API"
    api_v1_prefix: str = "/api/v1"
    environment: str = "development"

    database_url: str = "postgresql+psycopg2://resq:resqpass@localhost:5432/resqcorridor"

    jwt_secret_key: str = "dev-only-change-me-resqcorridor-jwt-secret-key-2026"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    osrm_base_url: str = "https://router.project-osrm.org"
    osrm_timeout_seconds: float = 5.0
    corridor_radius_meters: float = 75.0
    routing_service_url: str = ""
    routing_service_timeout_seconds: float = 20.0
    route_deviation_threshold_meters: float = 100.0
    route_reroute_cooldown_seconds: int = 45

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
