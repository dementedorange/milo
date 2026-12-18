import asyncio
import time
import uuid
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

MIN_CHARS = 12  # "lol", "ok", "gm" aren't worth remembering


class Memory:
    """Long-term memory in ChromaDB. Each user's messages are stored with their id,
    and recall is always filtered to that user, so one person's history never
    leaks into a reply to someone else."""

    def __init__(self, path: str | None = None, embedding_function: Any = None, collection: str = "messages"):
        client = (
            chromadb.PersistentClient(path=path, settings=ChromaSettings(anonymized_telemetry=False))
            if path
            else chromadb.EphemeralClient(settings=ChromaSettings(anonymized_telemetry=False))
        )
        kwargs = {"embedding_function": embedding_function} if embedding_function else {}
        self.col = client.get_or_create_collection(collection, metadata={"hnsw:space": "cosine"}, **kwargs)

    async def remember(self, user_id: int, text: str) -> bool:
        text = text.strip()
        if len(text) < MIN_CHARS:
            return False
        await asyncio.to_thread(
            self.col.add,
            ids=[uuid.uuid4().hex],
            documents=[text],
            metadatas=[{"user_id": str(user_id), "ts": time.time()}],
        )
        return True

    async def recall(self, user_id: int, query: str, limit: int = 3, max_distance: float = 0.6) -> list[str]:
        if not query.strip():
            return []
        res = await asyncio.to_thread(
            self.col.query, query_texts=[query], n_results=limit, where={"user_id": str(user_id)}
        )
        docs = (res.get("documents") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        # only things that are actually related; a weak match is worse than nothing in a prompt
        return [d for d, dist in zip(docs, dists, strict=False) if dist <= max_distance]

    async def forget(self, user_id: int) -> int:
        found = await asyncio.to_thread(self.col.get, where={"user_id": str(user_id)})
        ids = found.get("ids") or []
        if ids:
            await asyncio.to_thread(self.col.delete, ids=ids)
        return len(ids)

    async def count(self, user_id: int) -> int:
        found = await asyncio.to_thread(self.col.get, where={"user_id": str(user_id)})
        return len(found.get("ids") or [])
