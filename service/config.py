from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    app_url: str = "http://localhost:8001"
    frontend_url: str = "http://localhost:3000"
    debug: bool = False

    # Encryption (for tokens at rest)
    encryption_key: str = ""

    # Auth / JWT
    jwt_secret: str = "CHANGE-ME-IN-PRODUCTION"
    jwt_algorithm: str = "HS256"
    jwt_access_expiry_minutes: int = 30
    jwt_refresh_expiry_days: int = 7

    # Database
    database_url: str = "postgresql+asyncpg://user:pass@localhost:5432/growthcofounder"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Shopify
    shopify_client_id: str = ""
    shopify_client_secret: str = ""

    # Anthropic
    anthropic_api_key: str = ""

    # Meta Ads
    meta_app_id: str = ""
    meta_app_secret: str = ""

    # Google Ads
    google_client_id: str = ""
    google_client_secret: str = ""
    google_developer_token: str = ""

    # Amazon SP-API
    amazon_refresh_token: str = ""
    amazon_client_id: str = ""
    amazon_client_secret: str = ""
    amazon_marketplace_id: str = "A21TJRUUN4KGV"  # India

    # Flipkart
    flipkart_client_id: str = ""
    flipkart_client_secret: str = ""

    # Email (Resend)
    resend_api_key: str = ""
    report_from_email: str = "reports@strobdash.com"

    # Model routing
    # NOTE: claude-sonnet-4-20250514 retired 2026-06-15 → migrated to claude-sonnet-5.
    # On sonnet-5 adaptive thinking is ON by default when `thinking` is omitted; the
    # chat stream only reads text deltas so behaviour is unchanged, but expect a short
    # pre-text pause + higher token spend. Set thinking={"type":"disabled"} in the chat
    # stream if you want strict single-shot behaviour.
    haiku_model: str = "claude-haiku-4-5-20251001"
    sonnet_model: str = "claude-sonnet-5"
    # Reasoning tier — used by specialist agents (Attribution Analyst, CoS synthesizer).
    opus_model: str = "claude-opus-4-8"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
