from fastapi import FastAPI
from pydantic import BaseModel, Field

from .brain import Brain, Incoming


class ChatIn(BaseModel):
    user_id: int
    username: str = Field(min_length=1, max_length=64)
    channel_id: int = 0
    text: str = Field(min_length=1, max_length=2000)
    image_url: str | None = None


class ChatOut(BaseModel):
    reply: str
    mood: str
    recalled: int
    model: str


def create_api(brain: Brain) -> FastAPI:
    """The same brain over HTTP, for trying Milo without a Discord server
    or plugging it into something else."""
    app = FastAPI(title="Milo", version="0.3.0")

    @app.get("/health")
    async def health():
        return {"ok": True}

    @app.post("/chat", response_model=ChatOut)
    async def chat(body: ChatIn):
        r = await brain.reply(Incoming(body.user_id, body.username, body.channel_id, body.text, body.image_url))
        return ChatOut(reply=r.text, mood=r.mood.value, recalled=r.recalled, model=r.model)

    @app.delete("/memory/{user_id}")
    async def forget(user_id: int):
        return {"forgotten": await brain.memory.forget(user_id)}

    return app
