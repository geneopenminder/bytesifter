from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from python_agent.debugger_client import DebuggerClient
from python_agent.models import pretty_json


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend-jar", required=True)
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--class-name", default="com.example.demo.OrderService")
    parser.add_argument("--method-name", default="processOrder")
    parser.add_argument("--line", type=int, required=True)
    args = parser.parse_args()

    client = DebuggerClient(args.backend_jar, verbose=True)
    try:
        client.start()
        client.attach(args.host, args.port)
        bp = client.set_breakpoint(args.class_name, args.method_name, args.line)
        event = client.wait_for_event(timeout=90)
        result = {
            "breakpoint": bp,
            "event": event,
            "arguments": client.list_arguments(),
            "variables": client.list_variables(),
            "stackTrace": client.get_stack_trace(),
        }
        client.remove_breakpoint(bp["breakpointId"])
        client.resume()
        print(pretty_json(result))
    finally:
        try:
            client.close()
        except Exception:
            client.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
