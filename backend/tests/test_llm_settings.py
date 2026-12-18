import json

import pytest

from app.llm_settings import LLMConfigError, load_llm_settings


def _write(tmp_path, data):
    p = tmp_path / "settings.json"
    p.write_text(json.dumps(data))
    return p


def test_reads_token_model_and_base_url(tmp_path, monkeypatch):
    p = _write(tmp_path, {"env": {"ANTHROPIC_AUTH_TOKEN": "tok", "ANTHROPIC_MODEL": "m1", "ANTHROPIC_BASE_URL": "https://x"}})
    monkeypatch.setenv("CLAUDE_SETTINGS_PATH", str(p))
    s = load_llm_settings()
    assert (s.api_key, s.model, s.base_url) == ("tok", "m1", "https://x")


def test_repr_hides_key(tmp_path, monkeypatch):
    p = _write(tmp_path, {"env": {"ANTHROPIC_AUTH_TOKEN": "secret-value", "ANTHROPIC_MODEL": "m1"}})
    monkeypatch.setenv("CLAUDE_SETTINGS_PATH", str(p))
    assert "secret-value" not in repr(load_llm_settings())


def test_missing_file_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_SETTINGS_PATH", str(tmp_path / "nope.json"))
    with pytest.raises(LLMConfigError):
        load_llm_settings()


def test_missing_token_raises(tmp_path, monkeypatch):
    p = _write(tmp_path, {"env": {"ANTHROPIC_MODEL": "m1"}})
    monkeypatch.setenv("CLAUDE_SETTINGS_PATH", str(p))
    with pytest.raises(LLMConfigError, match="ANTHROPIC_AUTH_TOKEN"):
        load_llm_settings()


def test_missing_env_block_raises(tmp_path, monkeypatch):
    p = _write(tmp_path, {"model": "x"})
    monkeypatch.setenv("CLAUDE_SETTINGS_PATH", str(p))
    with pytest.raises(LLMConfigError, match="env"):
        load_llm_settings()
