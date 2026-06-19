import json
from typing import Any

import requests

from .config import get_settings


def ollama_generate(prompt: str, system: str | None = None, timeout: int = 90) -> str | None:
    settings = get_settings()
    if not settings.use_llm or not settings.ollama_base_url:
        return None
    payload: dict[str, Any] = {
        "model": settings.ollama_model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.1},
    }
    if system:
        payload["system"] = system
    try:
        response = requests.post(f"{settings.ollama_base_url.rstrip('/')}/api/generate", json=payload, timeout=timeout)
        response.raise_for_status()
        return response.json().get("response", "").strip()
    except Exception:
        return None


def extract_json_object(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
