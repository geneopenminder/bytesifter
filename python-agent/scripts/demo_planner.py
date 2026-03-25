from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from python_agent.models import pretty_json
from python_agent.ollama_client import OllamaClient
from python_agent.planner import Planner
from python_agent.source_indexer import build_source_index


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", required=True)
    parser.add_argument("--request", required=True)
    parser.add_argument("--model", default="qwen3:8b")
    args = parser.parse_args()

    planner = Planner(OllamaClient(model=args.model), verbose=True)
    plan = planner.plan(args.request, build_source_index(args.source_root))
    print(pretty_json(plan.to_dict()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
