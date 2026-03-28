from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SynthetiGuard-X"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    faiss_index_path: str = "artifacts/faiss/index.bin"
    faiss_metadata_path: str = "artifacts/faiss/memory.json"
    faiss_vectorizer_path: str = "artifacts/faiss/vectorizer.pkl"
    reports_dir: str = "artifacts/reports"
    synthetic_output_dir: str = "data/synthetic"
    uploads_dir: str = "data/raw"
    model_dir: str = "artifacts/models"

    llm_provider: str = "groq"
    openai_model: str = "gpt-4o-mini"
    openai_api_key: str | None = None
    groq_model: str = Field(
        default="llama-3.3-70b-versatile",
        validation_alias=AliasChoices("GROQ_MODEL", "LLM_MODEL"),
    )
    groq_api_key: str | None = None
    
    # CTGAN performance tuning
    ctgan_epochs: int = 100
    ctgan_batch_size: int = 500
    ctgan_max_train_rows: int = 20000
    ctgan_sampling_random_state: int = 42

    # Adaptive next-gen controls
    constraint_min_confidence: float = 0.65
    hard_constraint_min_confidence: float = 0.85
    privacy_min_score: float = 0.70
    quality_min_score: float = 0.72
    enable_shadow_testing: bool = True
    enable_adaptive_budget: bool = True
    profile_cache_size: int = 128
    strategy_cache_size: int = 128
    adaptive_policy_path: str = "artifacts/models/adaptive_policy.json"
    
    graph_corr_threshold: float = 0.3
    validation_pvalue_threshold: float = 0.05
    drs_acceptance_threshold: float = 70.0
    explainability_sample_size: int = 100
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    drs_ks_weight: float = 0.35
    drs_corr_weight: float = 0.25
    drs_constraint_weight: float = 0.20
    drs_ml_weight: float = 0.20
    feedback_samples_path: str = "artifacts/models/feedback_samples.csv"
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def faiss_index_path_obj(self) -> Path:
        return Path(self.faiss_index_path)

    @property
    def reports_dir_obj(self) -> Path:
        return Path(self.reports_dir)

    @property
    def uploads_dir_obj(self) -> Path:
        return Path(self.uploads_dir)
    
    @property
    def model_dir_obj(self) -> Path:
        return Path(self.model_dir)


@lru_cache
def get_settings() -> Settings:
    return Settings()




