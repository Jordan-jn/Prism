"""Single module that interacts with the LLM provider."""
from __future__ import annotations

import json
import urllib.request
import urllib.error
from typing import Optional

from .config import LLM_API_KEY, LLM_MODEL, LLM_PROVIDER


def call_llm(prompt: str) -> str:
    """Send a prompt to the configured LLM provider and return the response text.
    
    Times out in 10 seconds. Retries at most once. Raises RuntimeError on failure.
    Never logs or prints the API key.
    """
    if not LLM_API_KEY or not LLM_API_KEY.strip():
        raise RuntimeError("No LLM_API_KEY configured.")

    provider = (LLM_PROVIDER or "gemini").lower()
    
    for attempt in range(2):
        try:
            if provider == "gemini":
                model_name = LLM_MODEL or "gemini-1.5-flash"
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={LLM_API_KEY}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 200}
                }
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(
                    url,
                    data=data,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=10.0) as resp:
                    result = json.loads(resp.read().decode("utf-8"))
                    candidates = result.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            return parts[0].get("text", "")
                    return ""
            else:
                raise RuntimeError(f"Unsupported LLM provider: {provider}")
        except Exception as e:
            if attempt == 1:
                raise RuntimeError(f"LLM call failed after 2 attempts: {type(e).__name__}")
    
    return ""
