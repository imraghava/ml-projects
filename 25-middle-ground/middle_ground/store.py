"""Stories and leans, kept as an append-only log of events (JSON lines).

Locally the log lives in a folder. On the Space it is also copied every few minutes to a PRIVATE Hugging Face dataset
with `CommitScheduler`, and read back at start-up, so nothing is lost when the Space restarts. Each running copy
writes its own file, so two copies never overwrite each other.

Events: story (a new story, always "waiting"), status (waiting -> live | kept_back), read (the AI's middle-ground read),
lean (one reader's lean on one story).
"""

import json
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

LEANS = ("teller", "both", "other")
CATEGORIES = ["Family", "Partners", "Friends", "Work", "Housemates", "Neighbours", "Money", "Other"]


@dataclass
class Story:
    id: str
    number: int
    category: str
    title: str
    teller: str
    other: str
    question: str
    status: str = "waiting"
    example: bool = False
    created: float = 0.0
    read: str = ""
    leans: dict = field(default_factory=lambda: {k: 0 for k in LEANS})

    def total(self) -> int:
        return sum(self.leans.values())

    def shares(self) -> dict:
        n = self.total()
        return {k: (round(100 * v / n) if n else 0) for k, v in self.leans.items()}


class Store:
    def __init__(self, folder: Path, scheduler=None):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.lock = scheduler.lock if scheduler is not None else threading.Lock()
        self.file = self.folder / f"events-{uuid.uuid4().hex[:12]}.jsonl"
        self.stories: dict[str, Story] = {}
        self._load()

    # ---- reading the log -------------------------------------------------------------------------------------
    def _load(self):
        events = []
        for f in sorted(self.folder.glob("*.jsonl")):
            for line in f.read_text().splitlines():
                if line.strip():
                    try:
                        events.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        for e in sorted(events, key=lambda e: e.get("t", 0)):
            self._apply(e)

    def _apply(self, e):
        k = e.get("type")
        if k == "story":
            s = e["story"]
            self.stories[s["id"]] = Story(**{**s, "leans": {x: 0 for x in LEANS}})
        elif k == "status" and e["id"] in self.stories:
            self.stories[e["id"]].status = e["status"]
        elif k == "read" and e["id"] in self.stories:
            self.stories[e["id"]].read = e["read"]
        elif k == "lean" and e["id"] in self.stories and e.get("lean") in LEANS:
            self.stories[e["id"]].leans[e["lean"]] += 1
        elif k == "edit" and e["id"] in self.stories:
            for f in ("title", "teller", "other", "question", "category"):
                if f in e:
                    setattr(self.stories[e["id"]], f, e[f])

    def _write(self, e):
        e = {**e, "t": time.time()}
        with self.lock:
            with self.file.open("a") as fh:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
        self._apply(e)

    # ---- actions ---------------------------------------------------------------------------------------------
    def add(self, category, title, teller, other, question, example=False, status="waiting") -> Story:
        number = 1 + max((s.number for s in self.stories.values()), default=0)
        s = {"id": uuid.uuid4().hex[:10], "number": number, "category": category, "title": title.strip(),
             "teller": teller.strip(), "other": other.strip(), "question": question.strip(), "status": "waiting",
             "example": example, "created": time.time(), "read": ""}
        self._write({"type": "story", "story": s})
        if status != "waiting":
            self.set_status(s["id"], status)
        return self.stories[s["id"]]

    def set_status(self, sid, status):
        assert status in ("waiting", "live", "kept_back")
        self._write({"type": "status", "id": sid, "status": status})

    def set_read(self, sid, read):
        self._write({"type": "read", "id": sid, "read": read})

    def edit(self, sid, **fields):
        self._write({"type": "edit", "id": sid, **{k: v for k, v in fields.items() if v is not None}})

    def lean(self, sid, which):
        if which not in LEANS or sid not in self.stories or self.stories[sid].status != "live":
            return False
        self._write({"type": "lean", "id": sid, "lean": which})
        return True

    # ---- queries ---------------------------------------------------------------------------------------------
    def live(self) -> list[Story]:
        return sorted((s for s in self.stories.values() if s.status == "live"), key=lambda s: -s.created)

    def waiting(self) -> list[Story]:
        return sorted((s for s in self.stories.values() if s.status == "waiting"), key=lambda s: s.created)
