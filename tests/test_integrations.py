"""LLM (Groq) + GitLab write-back: verify graceful no-LLM / no-token behaviour."""

from agents import llm
from agents.config import Settings
from agents.summarizer import executive_summary
from server import gitlab_client


def test_llm_disabled_without_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    # provider groq, no key → disabled
    assert Settings(llm_provider="groq", groq_api_key="").llm_enabled is False


def test_llm_enabled_with_groq_key():
    assert Settings(llm_provider="groq", groq_api_key="gsk_x").llm_enabled is True


def test_llm_enabled_with_anthropic_key():
    assert Settings(llm_provider="anthropic", anthropic_api_key="sk-x").llm_enabled is True


def test_complete_returns_none_when_disabled(monkeypatch):
    monkeypatch.setattr(llm, "get_settings", lambda: Settings(groq_api_key=""))
    assert llm.complete("sys", "hi") is None


def test_summary_none_without_llm(blast, risk, decomposer, demo_diff, history):
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    # no key configured in the test environment → deterministic fallback (None)
    assert executive_summary("!1", blast, risk, decomp) is None


def test_post_mr_note_noop_without_token(monkeypatch):
    monkeypatch.setattr(
        gitlab_client, "get_settings", lambda: Settings(orbit_token="")
    )
    assert gitlab_client.post_mr_note("1", "2", "body") is None


def test_create_issue_noop_without_token(monkeypatch):
    monkeypatch.setattr(
        gitlab_client, "get_settings", lambda: Settings(orbit_token="")
    )
    assert gitlab_client.create_issue("1", "t", "body") is None
