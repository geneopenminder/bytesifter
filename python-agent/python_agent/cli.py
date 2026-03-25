from __future__ import annotations

import argparse
import sys

from .agent_loop import AgentLoop
from .debugger_client import DebuggerClient
from .models import pretty_json
from .ollama_client import OllamaClient
from .planner import Planner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI-assisted local JVM debugger agent")
    parser.add_argument("--source-root", required=True)
    parser.add_argument("--backend-jar", required=True)
    parser.add_argument("--model", default="qwen3:8b")
    parser.add_argument("--ollama-timeout", default=60.0, type=float)
    parser.add_argument("--verbose", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    planner = Planner(
        OllamaClient(model=args.model, timeout_seconds=args.ollama_timeout, verbose=args.verbose),
        verbose=args.verbose,
    )
    debugger_client = DebuggerClient(args.backend_jar, verbose=args.verbose)
    loop = AgentLoop(planner, debugger_client, verbose=args.verbose)
    loop.load(args.source_root)

    print("Interactive debugger CLI ready. Enter a request or type 'exit'.")
    while True:
        try:
            user_request = input("> ").strip()
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print()
            break

        if not user_request:
            continue
        if user_request.lower() in {"exit", "quit"}:
            break

        try:
            result = loop.run_request(user_request)
            print(pretty_json(result))
        except KeyboardInterrupt:
            print()
            continue
        except Exception as exc:
            print(pretty_json({"status": "error", "message": str(exc), "request": user_request}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
