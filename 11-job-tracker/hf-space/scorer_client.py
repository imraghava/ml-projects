"""Talks to the C# scorer: the exact ML.NET model, O*NET lookup and rules from the main app.

The scorer (src/JobPilot.Scorer) is a self-contained .NET program, started once and kept running.
Each request is one JSON line in and one JSON line out, the same JSON that POST /api/analyze returns.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT = HERE / "scorer" / "JobPilot.Scorer"


class Scorer:
    def __init__(self, path: str | os.PathLike | None = None):
        exe = Path(path or os.environ.get("JOBPILOT_SCORER", DEFAULT))
        if not exe.exists():
            raise FileNotFoundError(f"scorer not found at {exe}: build it with `dotnet publish src/JobPilot.Scorer`")
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)  # uploads can drop the exec bit
        self._proc = subprocess.Popen([str(exe), str(exe.parent)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      text=True, encoding="utf-8", bufsize=1)
        self._lock = threading.Lock()
        hello = json.loads(self._proc.stdout.readline())
        if not hello.get("ready"):
            raise RuntimeError(f"scorer did not start: {hello}")

    def analyze(self, title: str = "", posting: str = "", resume: str = "") -> dict:
        with self._lock:  # one request at a time keeps lines paired with answers
            self._proc.stdin.write(json.dumps({"title": title, "posting": posting, "resume": resume}) + "\n")
            self._proc.stdin.flush()
            return json.loads(self._proc.stdout.readline())

    def close(self) -> None:
        self._proc.stdin.close()
        self._proc.wait(timeout=10)
