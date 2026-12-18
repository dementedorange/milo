import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path

from .context import ChannelContext
from .llm import LLM, BudgetExceeded, Models
from .memory import Memory
from .mood import Mood, detect_mood, tone_for

log = logging.getLogger("milo.brain")

DEFAULT_PERSONA = """You are Milo, a friendly regular in this Discord server.
You're relaxed, a bit witty, and genuinely interested in people. You talk like a person, not an assistant:
short messages, no bullet points, no "As an AI". You remember things people told you and bring them up
naturally when it fits. If you don't know something, say so. Never make up facts about people."""


@dataclass
class Incoming:
    user_id: int
    username: str
    channel_id: int
    text: str
    image_url: str | None = None


@dataclass
class Reply:
    text: str
    mood: Mood
    recalled: int
    model: str


class Brain:
    """Everything that turns a message into a reply. No Discord code in here,
    so the same brain runs behind the bot, the HTTP API and the tests."""

    def __init__(
        self,
        llm: LLM,
        models: Models,
        memory: Memory,
        context: ChannelContext,
        persona: str = DEFAULT_PERSONA,
        recall_limit: int = 3,
    ):
        self.llm = llm
        self.models = models
        self.memory = memory
        self.context = context
        self.persona = persona
        self.recall_limit = recall_limit

    @classmethod
    def load_persona(cls, path: str) -> str:
        p = Path(path)
        return p.read_text(encoding="utf-8").strip() if p.is_file() else DEFAULT_PERSONA

    def build_messages(self, msg: Incoming, mood: Mood, memories: list[str]) -> list[dict]:
        system = [self.persona]
        if tone := tone_for(mood):
            system.append(f"Right now: {tone}")
        if memories:
            notes = "\n".join(f"- {m}" for m in memories)
            system.append(f"Things {msg.username} told you before (use only if relevant):\n{notes}")
        recent = self.context.recent(msg.channel_id)
        if recent:
            lines = "\n".join(f"{'Milo' if line.is_bot else line.author}: {line.text}" for line in recent)
            system.append(f"Recent messages in this channel:\n{lines}")

        user: str | list[dict] = f"{msg.username}: {msg.text}"
        if msg.image_url:
            user = [{"type": "text", "text": user}, {"type": "image_url", "image_url": {"url": msg.image_url}}]
        return [{"role": "system", "content": "\n\n".join(system)}, {"role": "user", "content": user}]

    async def reply(self, msg: Incoming) -> Reply:
        mood, memories = await asyncio.gather(
            detect_mood(msg.text, self.llm, self.models.fast),
            self.memory.recall(msg.user_id, msg.text, self.recall_limit),
        )
        model = self.models.vision if msg.image_url else self.models.chat
        messages = self.build_messages(msg, mood, memories)
        try:
            text = await self.llm.complete(messages, model=model, max_tokens=300, temperature=0.8)
        except BudgetExceeded:
            text = "I've talked way too much today. Catch me tomorrow?"
        except Exception:
            log.exception("reply failed")
            text = "My brain just blanked. Try that again in a sec?"
        text = text or "..."

        self.context.add(msg.channel_id, msg.username, msg.text)
        self.context.add(msg.channel_id, "Milo", text, is_bot=True)
        await self.memory.remember(msg.user_id, msg.text)
        return Reply(text=text, mood=mood, recalled=len(memories), model=model)
