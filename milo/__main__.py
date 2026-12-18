import argparse
import logging

from .app import build_brain
from .config import Settings


def main() -> None:
    p = argparse.ArgumentParser(prog="milo")
    p.add_argument("mode", choices=["bot", "api"], help="run the Discord bot or the HTTP API")
    p.add_argument("--port", type=int, default=8000)
    args = p.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    s = Settings()
    brain = build_brain(s)

    if args.mode == "api":
        import uvicorn

        from .api import create_api

        uvicorn.run(create_api(brain), host="0.0.0.0", port=args.port)
    else:
        from .bot import MiloBot

        if not s.discord_token:
            raise SystemExit("DISCORD_TOKEN is not set")
        MiloBot(brain).run(s.discord_token, log_handler=None)


if __name__ == "__main__":
    main()
