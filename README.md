# Milo

**A Discord companion bot that remembers people.**

Milo hangs out in a server like a regular. Mention it, reply to it or DM it, and it answers with what it already knows about you, what's been said in the channel, and how you seem to be feeling. Everything it remembers is per person, and anyone can wipe their own memory with `/forget`.

[![ci](https://github.com/dementedorange/milo/actions/workflows/ci.yml/badge.svg)](https://github.com/dementedorange/milo/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11+-3776ab)
![ChromaDB](https://img.shields.io/badge/memory-ChromaDB-orange)
![License](https://img.shields.io/badge/license-MIT-blue)

> I first built this as a bot for my friends' Discord server. This repo is the core of it, cleaned up, with the server-specific games and economy taken out.

## What it does

- **Long-term memory per user.** Messages worth keeping go into ChromaDB with the author's id. When someone talks to Milo, it recalls their own related messages (a filtered vector search) and puts the relevant ones in the prompt. Weak matches are dropped, because a half-related memory in a prompt is worse than none.
- **Channel context.** Milo also reads the last few messages in the channel, even ones that weren't addressed to it, so it can join a group conversation without being caught up first.
- **Mood-aware tone.** A cheap pattern check handles the obvious cases ("ugh", "I got the job!!"). Longer messages go to a small, fast model for a one-word mood label. The mood changes the instructions for the reply: calmer when someone is frustrated, gentler when they're down. If someone seems to be in real distress, Milo takes it seriously and points them to people who can help.
- **Model routing.** One OpenAI-compatible client, three jobs: a small fast model for mood, the main model for replies, and a vision model when someone posts an image. They can be the same model or three different ones, on OpenAI, Groq, Fireworks, Together, or a local server.
- **Guard rails.** Retries with backoff on rate limits and timeouts, a daily token budget that fails closed, `<think>` blocks stripped from reasoning models, replies capped to Discord's limit.
- **Privacy controls.** `/memory` shows how much Milo remembers about you, and `/forget` deletes all of it.

```mermaid
flowchart LR
    D[Discord message] --> B[Brain]
    H[HTTP /chat] --> B
    B --> M{Mood<br/>pattern, then fast model}
    B --> R[(ChromaDB<br/>recall where user_id = me)]
    B --> C[Channel context]
    M & R & C --> P[Prompt]
    P --> L{Image?}
    L -->|no| CM[Chat model]
    L -->|yes| VM[Vision model]
    CM & VM --> O[Reply] --> S[(Remember message)]
```

The brain has no Discord code in it. The bot, the HTTP API and the tests all drive the same `Brain.reply()`.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env        # add an API key, and a Discord token for the bot

python -m milo bot          # Discord
python -m milo api          # HTTP on :8000, no Discord needed
pytest                      # tests run offline with a fake model and a tiny local embedding
```

Try the API:

```bash
curl -s localhost:8000/chat -H 'content-type: application/json' \
  -d '{"user_id": 1, "username": "kai", "text": "I finally adopted that grey cat, her name is Pixel"}'

curl -s localhost:8000/chat -H 'content-type: application/json' \
  -d '{"user_id": 1, "username": "kai", "text": "any tips for keeping a cat off my desk?"}'
# the second reply knows about Pixel
```

With Docker (memory survives restarts in the volume):

```bash
docker build -t milo .
docker run --env-file .env -v milo-data:/data milo
```

### Discord setup

Create an application at the Discord developer portal, add a bot, turn on the **Message Content** intent, and invite it with the `bot` and `applications.commands` scopes. Milo replies when it's mentioned, when someone replies to one of its messages, and in DMs.

### Personality

The persona lives in `persona.md`. Change it and restart; nothing else needs to change.

## Layout

```
milo/
  brain.py    builds the prompt and the reply (framework-free)
  memory.py   ChromaDB store: remember, recall (per user), forget
  mood.py     pattern check, then fast-model classification
  context.py  rolling per-channel window with expiry
  llm.py      OpenAI-compatible client, retries, daily token budget
  bot.py      discord.py adapter and slash commands
  api.py      FastAPI adapter
tests/        memory isolation, recall threshold, routing, mood, budget, API
```

## Ideas I haven't built yet

- Summarise older memories per user instead of storing every message
- Let server admins set what Milo is allowed to remember
- Streaming replies, edited into the message as they arrive

## License

MIT
