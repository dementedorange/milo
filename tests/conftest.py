import hashlib

import numpy as np
import pytest
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from milo.brain import Brain
from milo.context import ChannelContext
from milo.llm import Models
from milo.memory import Memory


class WordHashEmbedding(EmbeddingFunction):
    """Bag-of-words hashed into 256 dims. Good enough to tell 'my dog Biscuit' from
    'tax returns' in tests, and needs no model download."""

    def __init__(self):
        pass

    def __call__(self, input: Documents) -> Embeddings:
        out = []
        for doc in input:
            v = np.zeros(256, dtype=np.float32)
            for w in doc.lower().split():
                w = w.strip(".,!?'\"")
                if len(w) > 2:
                    v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 256] += 1
            n = np.linalg.norm(v)
            out.append(v / n if n else v)
        return out

    @staticmethod
    def name() -> str:
        return "word-hash"

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config: dict) -> "WordHashEmbedding":
        return WordHashEmbedding()


class FakeLLM:
    def __init__(self, reply: str = "hey!", mood: str = "neutral"):
        self.reply = reply
        self.mood = mood
        self.calls: list[dict] = []

    async def complete(self, messages, *, model, max_tokens, temperature):
        self.calls.append({"messages": messages, "model": model})
        return self.mood if max_tokens <= 5 else self.reply


@pytest.fixture
def memory():
    import uuid

    return Memory(embedding_function=WordHashEmbedding(), collection=f"t{uuid.uuid4().hex[:8]}")


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def brain(llm, memory):
    return Brain(llm, Models(chat="chat-m", vision="vision-m", fast="fast-m"), memory, ChannelContext(size=4))
