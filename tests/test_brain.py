import pytest
from fastapi.testclient import TestClient

from milo.api import create_api
from milo.brain import Incoming
from milo.llm import BudgetExceeded, DailyBudget
from milo.mood import Mood, quick_mood


@pytest.mark.asyncio
async def test_reply_uses_memory_and_channel_context(brain, llm):
    await brain.memory.remember(7, "my sister Ana is getting married in June")
    brain.context.add(99, "jo", "anyone going to the wedding expo?")
    r = await brain.reply(Incoming(7, "kai", 99, "any advice for Ana, she is getting married in June"))
    system = llm.calls[-1]["messages"][0]["content"]
    assert "Ana is getting married" in system
    assert "jo: anyone going to the wedding expo?" in system
    assert r.recalled == 1 and r.model == "chat-m"


@pytest.mark.asyncio
async def test_images_go_to_the_vision_model(brain, llm):
    r = await brain.reply(Incoming(7, "kai", 1, "what do you think of my setup", image_url="https://example.test/a.png"))
    assert r.model == "vision-m"
    assert llm.calls[-1]["messages"][1]["content"][1]["type"] == "image_url"


@pytest.mark.asyncio
async def test_reply_is_remembered(brain):
    await brain.reply(Incoming(3, "kai", 1, "I just adopted a grey cat called Pixel"))
    assert await brain.memory.count(3) == 1


@pytest.mark.asyncio
async def test_budget_message(brain, llm):
    async def broke(*a, **k):
        raise BudgetExceeded("limit")

    llm.complete = broke
    r = await brain.reply(Incoming(3, "kai", 1, "hello there friend"))
    assert "tomorrow" in r.text


def test_quick_mood():
    assert quick_mood("ugh this build is so broken") == Mood.FRUSTRATED
    assert quick_mood("I got the job!!") == Mood.HAPPY
    assert quick_mood("how do I install python?") == Mood.CURIOUS
    assert quick_mood("just had lunch") is None


@pytest.mark.asyncio
async def test_distress_changes_the_tone(brain, llm):
    await brain.reply(Incoming(5, "kai", 1, "honestly no one cares anymore"))
    assert "helpline" in llm.calls[-1]["messages"][0]["content"]


def test_daily_budget_resets():
    t = [0.0]
    b = DailyBudget(100, clock=lambda: t[0])
    b.add(100)
    with pytest.raises(BudgetExceeded):
        b.check()
    t[0] += 86400
    b.check()


def test_api(brain):
    client = TestClient(create_api(brain))
    res = client.post("/chat", json={"user_id": 1, "username": "kai", "text": "tell me something fun"})
    assert res.status_code == 200
    assert res.json()["reply"] == "hey!"
    assert client.post("/chat", json={"user_id": 1, "username": "kai", "text": ""}).status_code == 422
