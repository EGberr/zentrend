"""Runtime configuration (environment variables prefixed with ZENTREND_, or a .env file at the repo root)."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ZENTREND_", env_file=ROOT / ".env", extra="ignore")

    data_dir: Path = ROOT / "data"
    web_dir: Path = ROOT / "web" / "dist"
    # A generic client name on purpose: no personal contact is sent to third parties.
    user_agent: str = "trend-research-client/1.0"

    # ── analyst ──────────────────────────────────────────────────────────────
    # auto = Anthropic API key if present, else the local Claude Code CLI, else the built-in writer.
    analyst: Literal["auto", "api", "cli", "local"] = "auto"
    model: str = "claude-opus-5-5"
    cli_model: str = "sonnet"
    effort: str = "medium"
    max_agent_turns: int = 8
    cli_timeout_s: int = 120

    # ── retrieval ────────────────────────────────────────────────────────────
    embedding_model: str = "Xenova/multilingual-e5-small"
    reranker_model: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
    use_dense: bool = True
    use_reranker: bool = True

    # ── background collection ────────────────────────────────────────────────
    scheduler: bool = True
    # Set by the Mac app: stop when the process that started the server is gone, even after a crash.
    exit_with_parent: bool = False

    # ── optional connectors (no key, no calls) ───────────────────────────────
    youtube_api_key: str = ""
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    ebay_client_id: str = ""
    ebay_client_secret: str = ""

    @property
    def db_path(self) -> Path:
        return self.data_dir / "zentrend.db"

    @property
    def model_cache(self) -> Path:
        return self.data_dir / "models"

    @property
    def analyst_mode(self) -> Literal["api", "cli", "local"]:
        has_key = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
        has_cli = claude_cli() is not None
        if self.analyst == "local":
            return "local"
        if self.analyst == "api":
            return "api" if has_key else "local"
        if self.analyst == "cli":
            return "cli" if has_cli else "local"
        return "api" if has_key else "cli" if has_cli else "local"


def claude_cli() -> str | None:
    """Apps started from Finder get a minimal PATH, so look in the usual install folders too."""
    found = shutil.which("claude")
    if found:
        return found
    for p in (Path.home() / ".local/bin/claude", Path("/opt/homebrew/bin/claude"), Path("/usr/local/bin/claude")):
        if p.exists():
            return str(p)
    return None


settings = Settings()
