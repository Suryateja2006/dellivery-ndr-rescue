"""Application configuration management."""

from pydantic_settings import BaseSettings
from typing import Literal
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str
    
    # TMS API
    tms_base_url: str
    tms_api_key: str
    tms_rate_limit_per_minute: int = 30
    
    # OpenAI API
    openai_api_key: str
    openai_model: str = "gpt-4o"
    
    # Security
    secret_key: str  # For HMAC-SHA256 phone lookup
    encryption_key: str  # Fernet key (base64)
    ops_api_key: str  # Operations dashboard authentication
    
    # Application
    environment: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"
    enable_eval_endpoints: bool = True  # Must be False in production
    
    # Background Jobs
    polling_interval_minutes: int = 5
    reminder_interval_minutes: int = 5
    reminder_wait_hours: int = 1
    escalation_wait_hours: int = 2
    
    # WebSocket
    ws_heartbeat_interval: int = 30
    
    # Retention
    data_retention_days: int = 90
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def validate_settings():
    """Validate critical settings on startup."""
    errors = []
    
    if settings.environment == "production":
        if settings.enable_eval_endpoints:
            errors.append("ENABLE_EVAL_ENDPOINTS must be false in production")
        
        if settings.ops_api_key == "your-operations-dashboard-api-key":
            errors.append("OPS_API_KEY must be set to a secure value in production")
        
        if settings.secret_key == "your-secret-key-for-hmac-and-jwt-generation":
            errors.append("SECRET_KEY must be set to a secure value in production")
        
        if settings.encryption_key == "your-fernet-encryption-key-base64":
            errors.append("ENCRYPTION_KEY must be set to a secure value in production")
    
    if errors:
        raise ValueError(f"Configuration errors: {'; '.join(errors)}")
    
    return True
