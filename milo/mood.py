import re
from enum import StrEnum

from .llm import LLM


class Mood(StrEnum):
    NEUTRAL = "neutral"
    HAPPY = "happy"
    CURIOUS = "curious"
    FRUSTRATED = "frustrated"
    SAD = "sad"
    DISTRESSED = "distressed"


# Obvious cases are caught by pattern, so most messages never cost a model call.
_PATTERNS: list[tuple[Mood, re.Pattern[str]]] = [
    (Mood.DISTRESSED, re.compile(r"\b(i can'?t (do this|cope|go on)|want to disappear|no one cares|hopeless)\b", re.IGNORECASE)),
    (Mood.SAD, re.compile(r"\b(sad|lonely|miss (him|her|them)|crying|heartbroken)\b", re.IGNORECASE)),
    (Mood.FRUSTRATED, re.compile(r"\b(annoyed|frustrated|so done|hate this|ugh+)\b", re.IGNORECASE)),
    (Mood.HAPPY, re.compile(r"\b(yay|let'?s go+|so happy|finally|got the job|passed)\b|!{2,}", re.IGNORECASE)),
    (Mood.CURIOUS, re.compile(r"^(how|why|what|when|where|who|can|does|is|should)\b.*\?$", re.IGNORECASE)),
]

_TONE = {
    Mood.NEUTRAL: "",
    Mood.HAPPY: "They're in a good mood. Match their energy.",
    Mood.CURIOUS: "They're asking something. Give a clear, direct answer first.",
    Mood.FRUSTRATED: "They're frustrated. Be calm and practical, no jokes at their expense.",
    Mood.SAD: "They seem down. Be warm and gentle, and listen more than you advise.",
    Mood.DISTRESSED: (
        "They may be in real distress. Be kind and present, take it seriously, gently encourage them "
        "to reach out to someone they trust or a local helpline, and don't joke."
    ),
}


def quick_mood(text: str) -> Mood | None:
    for mood, pattern in _PATTERNS:
        if pattern.search(text):
            return mood
    return None


async def detect_mood(text: str, llm: LLM, model: str) -> Mood:
    found = quick_mood(text)
    if found or len(text) < 25:
        return found or Mood.NEUTRAL
    labels = ", ".join(m.value for m in Mood)
    try:
        out = await llm.complete(
            [
                {"role": "system", "content": f"Classify the mood of the message. Reply with one word from: {labels}."},
                {"role": "user", "content": text[:500]},
            ],
            model=model,
            max_tokens=5,
            temperature=0,
        )
    except Exception:
        return Mood.NEUTRAL
    word = out.strip().lower().strip(".")
    return Mood(word) if word in {m.value for m in Mood} else Mood.NEUTRAL


def tone_for(mood: Mood) -> str:
    return _TONE[mood]
