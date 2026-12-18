import os
from dataclasses import dataclass, field


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


@dataclass(frozen=True)
class Settings:
    # Any OpenAI-compatible endpoint: OpenAI, Groq, Fireworks, Together, a local vLLM or Ollama.
    api_key: str = field(default_factory=lambda: _env("MILO_API_KEY"))
    base_url: str = field(default_factory=lambda: _env("MILO_BASE_URL", "https://api.openai.com/v1"))
    chat_model: str = field(default_factory=lambda: _env("MILO_CHAT_MODEL", "gpt-4.1-mini"))
    vision_model: str = field(default_factory=lambda: _env("MILO_VISION_MODEL") or _env("MILO_CHAT_MODEL", "gpt-4.1-mini"))
    fast_model: str = field(default_factory=lambda: _env("MILO_FAST_MODEL") or _env("MILO_CHAT_MODEL", "gpt-4.1-mini"))

    discord_token: str = field(default_factory=lambda: _env("DISCORD_TOKEN"))
    memory_path: str = field(default_factory=lambda: _env("MILO_MEMORY_PATH", "./data/memory"))
    persona_path: str = field(default_factory=lambda: _env("MILO_PERSONA", "persona.md"))

    daily_token_limit: int = field(default_factory=lambda: int(_env("MILO_DAILY_TOKENS", "300000")))
    recall_limit: int = 3
    context_messages: int = 8
