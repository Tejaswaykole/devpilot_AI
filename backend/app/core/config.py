from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_port: int = 8000
    frontend_url: str = "http://localhost:5173"

    # Supabase
    supabase_url: str = "https://omuokczcparvvgbnlbrh.supabase.co"
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""

    # Groq
    groq_api_key: str = ""
    groq_default_model: str = "openai/gpt-oss-120b"
    groq_timeout_seconds: float = 30.0

    # Rate Limiting
    ai_rate_limit_per_minute: int = 20

    # Execution (A3)
    execution_enabled: bool = False
    execution_sandbox_backend: str = "docker"
    execution_default_timeout_seconds: int = 30
    execution_max_timeout_seconds: int = 60
    execution_max_output_bytes: int = 65536
    execution_session_ttl_seconds: int = 300
    execution_cleanup_enabled: bool = True

    # Demo Auth (A13)
    demo_auth_enabled: bool = False
    demo_auth_secret: str = ""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
