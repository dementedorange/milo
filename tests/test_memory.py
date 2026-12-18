import pytest


@pytest.mark.asyncio
async def test_recall_is_per_user(memory):
    await memory.remember(1, "my dog Biscuit learned to sit today")
    await memory.remember(2, "my dog Rex hates the vacuum cleaner")
    found = await memory.recall(1, "how is your dog doing", limit=5, max_distance=1.0)
    assert found == ["my dog Biscuit learned to sit today"]


@pytest.mark.asyncio
async def test_short_messages_are_not_stored(memory):
    assert await memory.remember(1, "lol") is False
    assert await memory.count(1) == 0


@pytest.mark.asyncio
async def test_weak_matches_are_dropped(memory):
    await memory.remember(1, "I am studying for my driving test next week")
    assert await memory.recall(1, "favourite pizza topping", max_distance=0.6) == []


@pytest.mark.asyncio
async def test_forget(memory):
    await memory.remember(1, "I moved to Lisbon last spring")
    await memory.remember(1, "I play the cello on weekends")
    await memory.remember(2, "I work night shifts at a bakery")
    assert await memory.forget(1) == 2
    assert await memory.count(1) == 0
    assert await memory.count(2) == 1
