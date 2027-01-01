"""Zero-dependency AI code generation client (Gemini, Groq, OpenAI-compatible)."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from config import PROVIDERS

SYSTEM_PROMPT = """You are a concise Python coding assistant for university IT students.
Rules:
1. Return ONLY runnable Python 3 code inside a single ```python ... ``` code block.
2. Do NOT include any explanation outside the code block.
3. Use clear English text inside input() and print() prompts so Windows consoles display text cleanly.
4. Keep the code clean, beginner-friendly, and rely on Python's standard library whenever possible.
5. Handle basic edge cases cleanly (e.g., division by zero or invalid empty input when appropriate).
"""

CODE_BLOCK_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_python_code(text: str) -> str:
    """Extract Python source code from a markdown model response."""
    match = CODE_BLOCK_RE.search(text)
    if match:
        return match.group(1).strip() + "\n"
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 2:
            stripped = "\n".join(lines[1:])
        if stripped.endswith("```"):
            stripped = stripped[:-3]
    return stripped.strip() + "\n"


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return json.loads(body)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            err_json = json.loads(detail)
            if isinstance(err_json, dict) and "error" in err_json:
                err_obj = err_json["error"]
                if isinstance(err_obj, dict):
                    detail = err_obj.get("message", detail)
                else:
                    detail = str(err_obj)
        except json.JSONDecodeError:
            pass
        raise RuntimeError(f"API Error ({exc.code}): {detail[:400]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"مشكلة في الاتصال بالإنترنت أو السيرفر: {exc.reason}") from exc


def _call_gemini(user_prompt: str, cfg: dict[str, Any]) -> str:
    api_key = str(cfg.get("api_key", "")).strip()
    model = str(cfg.get("model") or PROVIDERS["gemini"]["default_model"]).strip()
    base_url = str(cfg.get("base_url") or PROVIDERS["gemini"]["base_url"]).rstrip("/")
    timeout = int(cfg.get("timeout_seconds", 60))

    url = f"{base_url}/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    result = _post_json(url, payload, headers, timeout)
    candidates = result.get("candidates") or []
    if not candidates:
        raise RuntimeError("الـ API مرجعش أي كود. جرب صياغة الطلب بشكل أوضح.")
    parts = candidates[0].get("content", {}).get("parts") or []
    text = "".join(str(p.get("text", "")) for p in parts)
    if not text.strip():
        raise RuntimeError("الرد فاضي من Gemini API.")
    return extract_python_code(text)


def _call_openai_compatible(user_prompt: str, cfg: dict[str, Any], provider: str) -> str:
    api_key = str(cfg.get("api_key", "")).strip()
    model = str(cfg.get("model") or PROVIDERS[provider]["default_model"]).strip()
    base_url = str(cfg.get("base_url") or PROVIDERS[provider]["base_url"]).rstrip("/")
    timeout = int(cfg.get("timeout_seconds", 60))

    url = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    result = _post_json(url, payload, headers, timeout)
    choices = result.get("choices") or []
    if not choices:
        raise RuntimeError("الـ API مرجعش أي كود.")
    text = str(choices[0].get("message", {}).get("content", ""))
    if not text.strip():
        raise RuntimeError("الرد فاضي من الـ API.")
    return extract_python_code(text)


def generate_code(task_description: str, cfg: dict[str, Any]) -> str:
    """Generate Python code for a natural-language task description."""
    api_key = str(cfg.get("api_key", "")).strip()
    if not api_key:
        raise RuntimeError("مفيش API Key متسجل. افتح الإعدادات وضيف مفتاح Gemini المجاني.")

    provider = str(cfg.get("provider", "gemini"))
    user_prompt = f"Write a complete Python 3 script for this task:\n{task_description.strip()}"
    if provider == "gemini":
        return _call_gemini(user_prompt, cfg)
    return _call_openai_compatible(user_prompt, cfg, provider)


def fix_code(current_code: str, error_output: str, cfg: dict[str, Any]) -> str:
    """Ask the configured AI provider to fix a failing Python script."""
    api_key = str(cfg.get("api_key", "")).strip()
    if not api_key:
        raise RuntimeError("مفيش API Key متسجل عشان نصلح الخطأ تلقائياً.")

    provider = str(cfg.get("provider", "gemini"))
    user_prompt = (
        "Fix this Python 3 script so it runs without errors.\n\n"
        f"CURRENT CODE:\n```python\n{current_code}\n```\n\n"
        f"ERROR OUTPUT:\n{error_output}\n"
    )
    if provider == "gemini":
        return _call_gemini(user_prompt, cfg)
    return _call_openai_compatible(user_prompt, cfg, provider)
