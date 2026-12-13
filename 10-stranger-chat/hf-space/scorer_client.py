"""Talks to the C# scorer: the exact ML.NET model and safety rules from the main app.

The scorer is a small self-contained .NET program (src/StrangerChat.Scorer). It is started
once and kept running; each message is one JSON line in and one JSON line out (~0.1 ms).
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import threading
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent / "scorer" / "StrangerChat.Scorer"


class Scorer:
    def __init__(self, path: str | os.PathLike | None = None):
        exe = Path(path or os.environ.get("STRANGER_SCORER", DEFAULT_PATH))
        if not exe.exists():
            raise FileNotFoundError(f"scorer not found at {exe}: build it with `dotnet publish src/StrangerChat.Scorer`")
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)  # uploads can drop the exec bit
        self._proc = subprocess.Popen(
            [str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1
        )
        self._lock = threading.Lock()
        hello = json.loads(self._proc.stdout.readline())
        if not hello.get("ready"):
            raise RuntimeError(f"scorer did not start: {hello}")
        self.threshold: float = hello["threshold"]

    def check(self, text: str) -> dict:
        """Returns allowed, label, risk, reason, scores, masked (contact details hidden) and hidden."""
        with self._lock:  # one request at a time keeps lines paired with answers
            self._proc.stdin.write(json.dumps({"text": text}) + "\n")
            self._proc.stdin.flush()
            return json.loads(self._proc.stdout.readline())

    def close(self) -> None:
        self._proc.stdin.close()
        self._proc.wait(timeout=5)
