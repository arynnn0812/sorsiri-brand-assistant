"""Quick check of which Gemini models your API key can use right now.

Run from backend/ with the venv active:
    python scripts/check_gemini.py [model ...]

Prints OK or the HTTP status + Google's error message per model. Never prints the key.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from google import genai  # noqa: E402

from app.config import get_settings  # noqa: E402

DEFAULT_MODELS = [
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3-flash",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
]


def main() -> None:
    settings = get_settings()
    client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())
    models = sys.argv[1:] or DEFAULT_MODELS
    print(f"Configured: GEMINI_MODEL={settings.gemini_model}  GEMINI_FALLBACK_MODEL={settings.gemini_fallback_model}\n")
    for name in models:
        try:
            resp = client.models.generate_content(model=name, contents="Reply with the single word: ok")
            print(f"OK    {name:28} -> {(resp.text or '').strip()[:20]!r}")
        except Exception as exc:  # noqa: BLE001
            code = getattr(exc, "code", None) or getattr(exc, "status_code", "?")
            msg = str(getattr(exc, "message", None) or exc).replace("\n", " ")[:160]
            print(f"FAIL  {name:28} -> {code}: {msg}")


if __name__ == "__main__":
    main()
