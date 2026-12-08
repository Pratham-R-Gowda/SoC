from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AGENT_")

    MODE: str = "mock"
    LLM_BASE_URL: str = ""
    LLM_MODEL: str = "nvidia/nemotron-3.5-lightning"
    LLM_API_KEY: str = ""
    DATABASE_URL: str = ""
    SHARED_SECRET: str = ""

    # Security: fail fast if mode is unknown
    @property
    def is_valid_mode(self) -> bool:
        return self.MODE in {"mock", "shadow", "live_readonly", "live"}


settings = AgentSettings()