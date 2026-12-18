"""Claude credentials for the chat feature, read from ~/.claude/settings.json.

The file's `env` block holds ANTHROPIC_AUTH_TOKEN, ANTHROPIC_BASE_URL and
ANTHROPIC_MODEL. In the container the file is mounted read-only at
/root/.claude/settings.json. CLAUDE_SETTINGS_PATH overrides the location.
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path


class LLMConfigError(RuntimeError):
    """Raised when Claude credentials cannot be loaded."""


@dataclass(frozen=True)
class LLMSettings:
    api_key: str
    model: str
    base_url: str | None = None

    def __repr__(self) -> str:  # never print the key
        return f"LLMSettings(model={self.model!r}, base_url={self.base_url!r}, api_key=***)"


def settings_path() -> Path:
    override = os.environ.get("CLAUDE_SETTINGS_PATH")
    return Path(override) if override else Path.home() / ".claude" / "settings.json"


def load_llm_settings() -> LLMSettings:
    path = settings_path()
    try:
        data = json.loads(path.read_text())
    except FileNotFoundError:
        raise LLMConfigError(f"Claude settings file not found: {path}") from None
    except (OSError, json.JSONDecodeError) as exc:
        raise LLMConfigError(f"Cannot read Claude settings file {path}: {exc.__class__.__name__}") from None

    env = data.get("env") if isinstance(data, dict) else None
    if not isinstance(env, dict):
        raise LLMConfigError(f"{path} has no 'env' block")

    key = env.get("ANTHROPIC_AUTH_TOKEN") or env.get("ANTHROPIC_API_KEY")
    model = env.get("ANTHROPIC_MODEL")
    if not key:
        raise LLMConfigError(f"{path}: env.ANTHROPIC_AUTH_TOKEN is missing")
    if not model:
        raise LLMConfigError(f"{path}: env.ANTHROPIC_MODEL is missing")
    return LLMSettings(api_key=key, model=model, base_url=env.get("ANTHROPIC_BASE_URL") or None)
