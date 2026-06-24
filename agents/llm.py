"""Thin, model-agnostic LLM client.

Agents call `complete()` for natural-language reasoning (e.g. the executive summary
on the MR comment). Two providers are supported out of the box:

  * groq      — OpenAI-compatible Chat Completions (fast + free tier). Default.
  * anthropic — Claude Messages API.

When no key is configured `complete()` returns ``None`` and every agent falls back
to its deterministic heuristic, so the whole pipeline still runs with zero
credentials.
"""

from __future__ import annotations

from .config import get_settings

GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
ANTHROPIC_ENDPOINT = "https://api.anthropic.com/v1/messages"


def llm_available() -> bool:
    return get_settings().llm_enabled


def complete(system: str, prompt: str, max_tokens: int = 500) -> str | None:
    """Return the model's text, or ``None`` if no LLM is configured/reachable."""
    s = get_settings()
    if not s.llm_enabled:
        return None
    try:
        if s.llm_provider == "groq":
            return _groq(s.groq_api_key, s.llm_model, system, prompt, max_tokens)
        if s.llm_provider == "anthropic":
            return _anthropic(s.anthropic_api_key, s.llm_model, system, prompt, max_tokens)
    except Exception:
        return None
    return None


def _groq(key: str, model: str, system: str, prompt: str, max_tokens: int) -> str | None:
    import httpx

    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.3,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    with httpx.Client(timeout=30) as client:
        r = client.post(GROQ_ENDPOINT, json=body, headers=headers)
        r.raise_for_status()
        data = r.json()
    return (data["choices"][0]["message"]["content"] or "").strip() or None


def _anthropic(key: str, model: str, system: str, prompt: str, max_tokens: int) -> str | None:
    import httpx

    body = {
        "model": model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": prompt}],
    }
    headers = {
        "x-api-key": key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    with httpx.Client(timeout=30) as client:
        r = client.post(ANTHROPIC_ENDPOINT, json=body, headers=headers)
        r.raise_for_status()
        data = r.json()
    parts = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
    return "\n".join(parts).strip() or None
