from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path
from queue import Queue
from typing import Callable


class BackendProcess:
    def __init__(self, jar_path: str | Path, on_stdout: Callable[[str], None], on_stderr: Callable[[str], None]) -> None:
        self.jar_path = Path(jar_path).expanduser().resolve()
        self.on_stdout = on_stdout
        self.on_stderr = on_stderr
        self.process: subprocess.Popen[str] | None = None
        self._stdout_thread: threading.Thread | None = None
        self._stderr_thread: threading.Thread | None = None

    def start(self) -> None:
        if self.process is not None:
            return
        self.process = subprocess.Popen(
            ["java", "--add-modules", "jdk.jdi", "-jar", str(self.jar_path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        assert self.process.stdout is not None
        assert self.process.stderr is not None
        self._stdout_thread = threading.Thread(target=self._pump_stream, args=(self.process.stdout, self.on_stdout), daemon=True)
        self._stderr_thread = threading.Thread(target=self._pump_stream, args=(self.process.stderr, self.on_stderr), daemon=True)
        self._stdout_thread.start()
        self._stderr_thread.start()

    def send_line(self, line: str) -> None:
        if self.process is None or self.process.stdin is None:
            raise RuntimeError("backend not started")
        self.process.stdin.write(line)
        self.process.stdin.flush()

    def stop(self) -> None:
        process = self.process
        self.process = None
        if process is None:
            return
        try:
            if process.stdin:
                process.stdin.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()

    def _pump_stream(self, stream, callback: Callable[[str], None]) -> None:
        for line in stream:
            callback(line.rstrip("\n"))
