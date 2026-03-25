from __future__ import annotations

import itertools
import queue
import sys
import threading
from pathlib import Path
from typing import Any

from .backend_process import BackendProcess
from .protocol import decode_message, encode_message


class DebuggerClient:
    def __init__(self, backend_jar: str | Path, verbose: bool = False) -> None:
        self.backend_jar = Path(backend_jar).expanduser().resolve()
        self.verbose = verbose
        self._request_counter = itertools.count(1)
        self._responses: dict[str, queue.Queue[dict[str, Any]]] = {}
        self._events: queue.Queue[dict[str, Any]] = queue.Queue()
        self._lock = threading.Lock()
        self._backend = BackendProcess(self.backend_jar, self._on_stdout, self._on_stderr)

    def start(self) -> None:
        self._backend.start()
        self._send_command("ping")

    def stop(self) -> None:
        self._backend.stop()

    def close(self) -> dict[str, Any]:
        try:
            return self._send_command("close")
        finally:
            self.stop()

    def attach(self, host: str, port: int) -> dict[str, Any]:
        return self._send_command("attach", host=host, port=port)

    def detach(self) -> dict[str, Any]:
        return self._send_command("detach")

    def set_breakpoint(self, class_name: str, method_name: str, line: int, auto_remove_after_hit: bool = False) -> dict[str, Any]:
        return self._send_command(
            "setBreakpoint",
            className=class_name,
            methodName=method_name,
            line=line,
            autoRemoveAfterHit=auto_remove_after_hit,
        )

    def enable_breakpoint(self, breakpoint_id: str) -> dict[str, Any]:
        return self._send_command("enableBreakpoint", breakpointId=breakpoint_id)

    def disable_breakpoint(self, breakpoint_id: str) -> dict[str, Any]:
        return self._send_command("disableBreakpoint", breakpointId=breakpoint_id)

    def remove_breakpoint(self, breakpoint_id: str) -> dict[str, Any]:
        return self._send_command("removeBreakpoint", breakpointId=breakpoint_id)

    def wait_for_event(self, timeout: float | None = None) -> dict[str, Any]:
        millis = 0 if timeout is None else int(timeout * 1000)
        response = self._send_command("waitForEvent", timeoutMillis=millis)
        if response.get("eventReceived") is False:
            raise TimeoutError("timed out waiting for debugger event")
        return response

    def list_arguments(self) -> dict[str, Any]:
        return self._send_command("listArguments")

    def list_variables(self) -> dict[str, Any]:
        return self._send_command("listVariables")

    def read_variable(self, name: str) -> dict[str, Any]:
        return self._send_command("readVariable", name=name)

    def get_stack_trace(self, max_frames: int = 20) -> dict[str, Any]:
        return self._send_command("getStackTrace", maxFrames=max_frames)

    def resume(self) -> dict[str, Any]:
        return self._send_command("resume")

    def _send_command(self, command: str, **payload: Any) -> dict[str, Any]:
        request_id = str(next(self._request_counter))
        message = {"requestId": request_id, "command": command, **payload}
        response_queue: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=1)
        with self._lock:
            self._responses[request_id] = response_queue
            self._backend.send_line(encode_message(message).decode("utf-8"))
        response = response_queue.get(timeout=30)
        if response.get("type") == "error":
            raise RuntimeError(f"{response.get('errorCode')}: {response.get('message')}")
        return response

    def _on_stdout(self, line: str) -> None:
        if not line:
            return
        message = decode_message(line)
        request_id = message.get("requestId")
        if request_id is not None:
            response_queue = self._responses.pop(str(request_id), None)
            if response_queue is not None:
                response_queue.put(message)
            return
        if message.get("type") == "event":
            self._events.put(message)

    def _on_stderr(self, line: str) -> None:
        if self.verbose and line:
            print(f"[backend] {line}", file=sys.stderr)
