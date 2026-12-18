import time
from collections import deque
from dataclasses import dataclass


@dataclass
class Line:
    author: str
    text: str
    is_bot: bool
    ts: float


class ChannelContext:
    """The last few messages in each channel, so Milo can follow a group conversation
    and not only the message it was pinged in. Old channels expire after an hour of silence."""

    def __init__(self, size: int = 8, ttl: float = 3600, clock=time.time):
        self.size = size
        self.ttl = ttl
        self.clock = clock
        self._lines: dict[int, deque[Line]] = {}

    def add(self, channel_id: int, author: str, text: str, is_bot: bool = False) -> None:
        q = self._lines.setdefault(channel_id, deque(maxlen=self.size))
        q.append(Line(author, text[:500], is_bot, self.clock()))

    def recent(self, channel_id: int) -> list[Line]:
        q = self._lines.get(channel_id)
        if not q:
            return []
        if self.clock() - q[-1].ts > self.ttl:
            del self._lines[channel_id]
            return []
        return list(q)
