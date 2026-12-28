"""Settings, read from environment variables or a local .env file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore", env_ignore_empty=True)

    database_url: str = f"sqlite:///{ROOT / 'researchpilot.db'}"

    # auto = Gemini when a key is set, otherwise the extractive baseline.
    llm_provider: Literal["auto", "gemini", "baseline"] = "auto"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_base_url: str | None = None  # only for tests

    tavily_api_key: SecretStr | None = None
    tavily_base_url: str = "https://api.tavily.com"

    # auto = the neural models when they can be loaded, otherwise simple word matching.
    models: Literal["auto", "neural", "simple"] = "auto"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    nli_model: str = "cross-encoder/nli-deberta-v3-small"

    max_tasks: int = Field(default=4, ge=1, le=6)
    max_rounds: int = Field(default=2, ge=1, le=3)
    results_per_search: int = Field(default=5, ge=1, le=10)
    passages_per_task: int = Field(default=8, ge=1, le=20)
    max_source_chars: int = 20_000

    @property
    def provider(self) -> str:
        if self.llm_provider == "auto":
            return "gemini" if self.gemini_api_key else "baseline"
        return self.llm_provider


@lru_cache
def get_settings() -> Settings:
    return Settings()


# USD per million tokens (input, output), paid tier. Prices change: check
# https://ai.google.dev/gemini-api/docs/pricing before you quote a cost.
MODEL_PRICES = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-3.8-flash": (1.50, 7.50),  # rate from 1 January 2027
    "extractive-baseline": (0.0, 0.0),
}
TAVILY_CREDIT_USD = 0.008  # pay-as-you-go; the first 1,000 credits a month are free


def llm_cost(model: str, tokens_in: int, tokens_out: int) -> float | None:
    price = MODEL_PRICES.get(model)
    return None if price is None else (tokens_in * price[0] + tokens_out * price[1]) / 1_000_000
