"""
Minimal LLM client for the v2 pipeline: Groq's OpenAI-compatible endpoint, retries on
rate limits, optional JSON mode, and an on-disk response cache.

The cache (SEEKAI_LLM_CACHE=1, used by the eval harness) keys on model + messages +
parameters, so re-running an evaluation, or an ablation that only changes
post-processing, costs no API calls. Groq's free tier allows ~100 requests per model
per day, which makes this the difference between one experiment a day and many.
"""

import hashlib
import json
import re
import logging
import os
import time
from dataclasses import dataclass

import httpx

log = logging.getLogger("seekai.llm")

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".cache", "llm")


class RateLimited(RuntimeError):
    """Daily request quota exhausted; retrying will not help until it resets."""


@dataclass
class Completion:
    text: str
    cached: bool
    ms: int
    usage: dict


def _cache_path(payload: dict) -> str:
    key = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return os.path.join(CACHE_DIR, key[:2], key + ".json")


def complete(messages: list, model: str, *, json_mode: bool = False, max_tokens: int = 1200,
             temperature: float = 0.0, reasoning_effort: str = "low", timeout: float = 60.0,
             allow_cache: bool = False) -> Completion:
    payload = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    if model.startswith("openai/gpt-oss"):
        payload["reasoning_effort"] = reasoning_effort
    elif model.startswith("qwen/"):
        payload["reasoning_format"] = "hidden"  # Groq: keep Qwen's reasoning out of the answer text
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    use_cache = allow_cache and os.getenv("SEEKAI_LLM_CACHE") == "1"
    path = _cache_path(payload)
    if use_cache and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return Completion(data["text"], True, 0, data.get("usage", {}))

    t0 = time.perf_counter()
    delay = 3.0
    for attempt in range(7):
        try:
            r = httpx.post(GROQ_URL, headers={"Authorization": f"Bearer {os.getenv('groq', '')}"},
                           json=payload, timeout=timeout)
        except httpx.HTTPError as exc:
            if attempt == 6:
                raise
            log.warning("LLM transport error %s; retrying in %.0fs", type(exc).__name__, delay)
            time.sleep(delay)
            delay = min(delay * 2, 60)
            continue
        if r.status_code == 429:
            remaining = r.headers.get("x-ratelimit-remaining-requests")
            if remaining == "0":
                raise RateLimited(f"{model}: daily request quota used up (resets in "
                                  f"{r.headers.get('x-ratelimit-reset-requests', '?')})")
            wait = float(r.headers.get("retry-after", delay))
            log.warning("LLM rate limited (tokens/min); retrying in %.0fs", wait)
            time.sleep(wait)
            continue
        if r.status_code >= 500 and attempt < 6:
            time.sleep(delay)
            delay = min(delay * 2, 60)
            continue
        if r.status_code == 400 and json_mode and "json" in r.text.lower():
            # model could not produce valid JSON in JSON mode: retry once without it
            payload.pop("response_format", None)
            json_mode = False
            continue
        r.raise_for_status()
        data = r.json()
        text = (data["choices"][0]["message"].get("content") or "").strip()
        # reasoning models outside the gpt-oss family (Qwen3) may inline their thinking
        text = re.sub(r"<think>.*?</think>\s*", "", text, flags=re.S).strip()
        usage = data.get("usage", {})
        if use_cache:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"text": text, "usage": usage, "model": model}, f)
        return Completion(text, False, round((time.perf_counter() - t0) * 1000), usage)
    raise RuntimeError("LLM request failed after retries")
