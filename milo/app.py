from .brain import Brain
from .config import Settings
from .context import ChannelContext
from .llm import DailyBudget, Models, OpenAICompatible
from .memory import Memory


def build_brain(s: Settings) -> Brain:
    if not s.api_key:
        raise SystemExit("MILO_API_KEY is not set (see .env.example)")
    llm = OpenAICompatible(s.api_key, s.base_url, DailyBudget(s.daily_token_limit))
    return Brain(
        llm=llm,
        models=Models(chat=s.chat_model, vision=s.vision_model, fast=s.fast_model),
        memory=Memory(s.memory_path),
        context=ChannelContext(size=s.context_messages),
        persona=Brain.load_persona(s.persona_path),
        recall_limit=s.recall_limit,
    )
