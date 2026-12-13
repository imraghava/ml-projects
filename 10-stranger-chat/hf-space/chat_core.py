"""The chat itself, in plain Python: pairing strangers, delivering or blocking messages.

It mirrors the C# app (ChatHub, MatchMaker, RateLimiter). The web page polls `view()` about once
a second, so there is no WebSocket code here. Everything lives in memory: no accounts, no history.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable

MAX_LENGTH = 500
RATE_MAX, RATE_WINDOW = 5, 5.0      # at most 5 messages in any 5 seconds
IDLE_TIMEOUT = 25.0                 # a tab that stops polling for this long has left


@dataclass
class Event:
    kind: str                # "message", "blocked", "note"
    sender: str | None       # who wrote it (None for notes)
    text: str
    only_for: str | None = None   # shown to one person only (blocked messages, notes)
    reason: str | None = None
    risk: float = 0.0


@dataclass
class User:
    id: str
    last_seen: float
    partner: str | None = None
    room: list[Event] | None = None
    state: str = "idle"      # idle, waiting, chatting, ended
    sent: deque = field(default_factory=deque)


class ChatServer:
    def __init__(self, check: Callable[[str], dict], clock: Callable[[], float] = time.monotonic):
        self._check = check
        self._clock = clock
        self._lock = threading.RLock()
        self._users: dict[str, User] = {}
        self._waiting: list[str] = []

    # ---------- presence ----------
    def touch(self, uid: str) -> User:
        with self._lock:
            now = self._clock()
            user = self._users.get(uid)
            if user is None:
                user = self._users[uid] = User(uid, now)
            user.last_seen = now
            for other in [u for u in self._users.values() if now - u.last_seen > IDLE_TIMEOUT]:
                self._leave(other.id)
                del self._users[other.id]
            return user

    def online(self) -> int:
        with self._lock:
            return len(self._users)

    # ---------- actions ----------
    def find_stranger(self, uid: str) -> None:
        with self._lock:
            user = self.touch(uid)
            self._leave(uid)
            if uid in self._waiting:
                return
            partner_id = next((w for w in self._waiting if w != uid), None)
            if partner_id is None:
                self._waiting.append(uid)
                user.state, user.room = "waiting", []
                return
            self._waiting.remove(partner_id)
            partner = self._users[partner_id]
            room: list[Event] = [Event("note", None, "You're now chatting with a random stranger. Say hi! 👋")]
            for a, b in ((user, partner), (partner, user)):
                a.partner, a.room, a.state = b.id, room, "chatting"

    def send(self, uid: str, text: str) -> None:
        text = (text or "").strip()
        if not text:
            return
        with self._lock:
            user = self.touch(uid)
            if user.state != "chatting" or user.room is None:
                return
            room = user.room
            if len(text) > MAX_LENGTH:
                room.append(Event("blocked", uid, text[:MAX_LENGTH], uid, f"Messages can be up to {MAX_LENGTH} characters."))
                return
            now = self._clock()
            while user.sent and now - user.sent[0] >= RATE_WINDOW:
                user.sent.popleft()
            if len(user.sent) >= RATE_MAX:
                room.append(Event("blocked", uid, text, uid, "You're sending messages too fast. Wait a moment."))
                return
            user.sent.append(now)

        verdict = self._check(text)   # the ML.NET model, outside the lock: other chats keep flowing

        with self._lock:
            if user.room is not room:  # the chat ended while the message was being checked
                return
            if not verdict["allowed"]:
                room.append(Event("blocked", uid, text, uid, verdict["reason"], verdict["risk"]))
                return
            room.append(Event("message", uid, verdict["masked"]))
            if verdict.get("hidden"):
                room.append(Event("note", None, "🔒 Links, emails and phone numbers are hidden to keep you safe.", uid))

    def leave(self, uid: str) -> None:
        with self._lock:
            self.touch(uid)
            self._leave(uid)
            self._users[uid].state, self._users[uid].room = "idle", None

    def report(self, uid: str) -> None:
        with self._lock:
            user = self.touch(uid)
            room = user.room
            self._leave(uid)
            user.state = "ended"
            user.room = (room or []) + [Event("note", None, "Thanks for reporting. That chat has been ended.")]

    def _leave(self, uid: str) -> None:
        if uid in self._waiting:
            self._waiting.remove(uid)
        user = self._users.get(uid)
        if user is None or user.partner is None:
            return
        partner = self._users.get(user.partner)
        if partner is not None and partner.partner == uid:
            partner.room = list(partner.room or []) + [Event("note", None, "The stranger has left the chat.")]
            partner.partner, partner.state = None, "ended"
        user.partner = None

    # ---------- what one person sees ----------
    def view(self, uid: str) -> tuple[str, list[Event]]:
        with self._lock:
            user = self.touch(uid)
            events = [e for e in (user.room or []) if e.only_for in (None, uid)]
            return user.state, events
