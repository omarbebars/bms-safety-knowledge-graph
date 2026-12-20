"""Runtime configuration read from environment variables (and .env if present)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

DATA = ROOT / "data"
SEED_DIR = DATA / "seed"
DOCS_DIR = DATA / "docs"
RAW_DIR = DATA / "raw"
PROCESSED_DIR = DATA / "processed"
EVAL_DIR = ROOT / "eval"


@dataclass(frozen=True)
class Settings:
    """Settings resolved from the environment at call time."""

    neo4j_uri: str
    neo4j_user: str
    neo4j_password: str
    llm_provider: str


def get_settings() -> Settings:
    """Read settings from the environment."""
    provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    if not provider:
        if os.getenv("ANTHROPIC_API_KEY"):
            provider = "anthropic"
        elif os.getenv("OPENAI_API_KEY"):
            provider = "openai"
        else:
            provider = "fake"
    return Settings(
        neo4j_uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        neo4j_user=os.getenv("NEO4J_USER", "neo4j"),
        neo4j_password=os.getenv("NEO4J_PASSWORD", "change-me"),
        llm_provider=provider,
    )
