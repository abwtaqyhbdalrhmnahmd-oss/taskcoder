"""Local configuration storage kept outside the repository to protect API keys."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".taskcoder"
CONFIG_FILE = CONFIG_DIR / "config.json"

PROVIDERS: dict[str, dict[str, str]] = {
    "gemini": {
        "label": "Gemini API (مجاني من Google AI Studio)",
        "default_model": "gemini-2.5-flash",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
    },
    "groq": {
        "label": "Groq API (سريع ومجاني)",
        "default_model": "llama-3.3-70b-versatile",
        "base_url": "https://api.groq.com/openai/v1",
    },
    "openai": {
        "label": "OpenAI / OpenRouter (متوافق مع OpenAI)",
        "default_model": "gpt-4o-mini",
        "base_url": "https://api.openai.com/v1",
    },
}

DEFAULT_CONFIG: dict[str, Any] = {
    "provider": "gemini",
    "api_key": "",
    "model": PROVIDERS["gemini"]["default_model"],
    "base_url": PROVIDERS["gemini"]["base_url"],
    "timeout_seconds": 60,
}


def load_config() -> dict[str, Any]:
    """Load saved configuration merged with defaults."""
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        try:
            raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                cfg.update(raw)
        except (OSError, json.JSONDecodeError):
            pass

    provider = str(cfg.get("provider", "gemini"))
    if provider not in PROVIDERS:
        provider = "gemini"
        cfg["provider"] = provider

    if not cfg.get("model"):
        cfg["model"] = PROVIDERS[provider]["default_model"]
    if not cfg.get("base_url"):
        cfg["base_url"] = PROVIDERS[provider]["base_url"]
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    """Persist configuration safely inside ~/.taskcoder/config.json."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def has_api_key(cfg: dict[str, Any] | None = None) -> bool:
    """Return True if a non-empty API key is configured."""
    current = cfg if cfg is not None else load_config()
    return bool(str(current.get("api_key", "")).strip())
