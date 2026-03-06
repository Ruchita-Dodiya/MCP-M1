"""
Configuration management with secret manager support and startup validation.
Implements SEC-022, SEC-023: Secrets management and configuration validation.
"""
import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """Application settings with validation."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Database
    database_url: str = Field(..., description="PostgreSQL connection string")
    
    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0")
    
    # Security - SEC-022: Secrets from environment/secret manager
    secret_key: str = Field(..., description="JWT secret key (must be from secret manager in production)")
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30)
    refresh_token_expire_days: int = Field(default=7)
    
    # Environment
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    
    # CORS - SEC-024: Security headers
    allowed_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    
    # Rate Limiting - SEC-020
    rate_limit_per_minute: int = Field(default=60)
    rate_limit_per_hour: int = Field(default=1000)
    
    # External Services - SEC-022: Load from secret manager
    payment_gateway_api_key: Optional[str] = None
    payment_gateway_secret: Optional[str] = None
    shipping_provider_api_key: Optional[str] = None
    shipping_provider_secret: Optional[str] = None
    
    # Logging
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="json")
    
    # Multi-Region
    default_region: str = Field(default="us-east-1")
    supported_regions: List[str] = Field(default_factory=lambda: ["us-east-1", "eu-west-1"])
    
    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        """SEC-022: Fail fast if secret key is missing or weak."""
        if not v or len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        if v == "your-secret-key-here-change-in-production":
            raise ValueError("SECRET_KEY must be changed from default value")
        return v
    
    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """SEC-023: Validate environment setting."""
        allowed = ["development", "staging", "production"]
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}")
        return v
    
    @field_validator("debug")
    @classmethod
    def validate_debug(cls, v: bool, info) -> None:
        """SEC-023: Disable debug in production."""
        if info.data.get("environment") == "production" and v:
            raise ValueError("DEBUG must be False in production")
    
    @field_validator("allowed_origins")
    @classmethod
    def validate_cors(cls, v: List[str]) -> List[str]:
        """SEC-024: Validate CORS origins."""
        if not v:
            raise ValueError("ALLOWED_ORIGINS must not be empty")
        return v
    
    def load_secrets_from_manager(self) -> None:
        """
        SEC-022: Load secrets from secret manager.
        In production, this should connect to AWS Secrets Manager, Azure Key Vault, etc.
        """
        # Placeholder for secret manager integration
        # In production, implement actual secret manager client
        pass
    
    def validate_required_secrets(self) -> None:
        """SEC-022: Validate all required secrets are present."""
        required_secrets = {
            "secret_key": self.secret_key,
            "database_url": self.database_url,
        }
        
        missing = [key for key, value in required_secrets.items() if not value]
        if missing:
            raise ValueError(f"Missing required secrets: {', '.join(missing)}")


# Global settings instance
settings = Settings()

# SEC-023: Validate configuration at startup
try:
    settings.validate_required_secrets()
except ValueError as e:
    raise RuntimeError(f"Configuration validation failed: {e}") from e
