from chat_core import RATE_MAX, ChatServer


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def fake_check(text):
    bad = "idiot" in text
    return {"allowed": not bad, "label": "Abusive" if bad else "Safe", "risk": 0.99 if bad else 0.01,
            "reason": "abusive" if bad else None, "masked": text.replace("me@x.com", "[hidden]"),
            "hidden": "me@x.com" in text}


def make():
    clock = Clock()
    return ChatServer(fake_check, clock), clock


def texts(server, uid):
    return [(e.kind, e.text) for e in server.view(uid)[1] if e.kind != "note"]


def test_two_people_are_paired_and_messages_are_delivered():
    s, _ = make()
    s.find_stranger("alice")
    assert s.view("alice")[0] == "waiting"
    s.find_stranger("bob")
    assert s.view("alice")[0] == s.view("bob")[0] == "chatting"
    s.send("alice", "hi bob")
    assert texts(s, "bob") == [("message", "hi bob")]


def test_blocked_messages_are_seen_only_by_the_sender():
    s, _ = make()
    s.find_stranger("alice"); s.find_stranger("bob")
    s.send("bob", "you idiot")
    assert texts(s, "bob") == [("blocked", "you idiot")]
    assert texts(s, "alice") == []


def test_contact_details_are_hidden():
    s, _ = make()
    s.find_stranger("alice"); s.find_stranger("bob")
    s.send("alice", "mail me@x.com")
    assert texts(s, "bob") == [("message", "mail [hidden]")]


def test_leaving_tells_the_partner_and_next_finds_someone_new():
    s, _ = make()
    s.find_stranger("alice"); s.find_stranger("bob"); s.find_stranger("carol")
    s.find_stranger("bob")                      # bob taps Next: he meets carol, who was waiting
    assert s.view("alice")[0] == "ended"
    assert s.view("alice")[1][-1].text == "The stranger has left the chat."
    assert s.view("bob")[0] == s.view("carol")[0] == "chatting"


def test_rate_limit():
    s, clock = make()
    s.find_stranger("alice"); s.find_stranger("bob")
    for i in range(RATE_MAX + 1):
        s.send("alice", f"m{i}")
    assert [k for k, _ in texts(s, "alice")].count("blocked") == 1
    clock.now += 5
    s.send("alice", "later")
    assert texts(s, "bob")[-1] == ("message", "later")


def test_people_who_close_the_tab_are_removed():
    s, clock = make()
    s.find_stranger("alice"); s.find_stranger("bob")
    clock.now += 30
    s.view("alice")                             # only alice is still polling
    assert s.view("alice")[0] == "ended"
    assert s.online() == 1


def test_report_ends_the_chat_for_both():
    s, _ = make()
    s.find_stranger("alice"); s.find_stranger("bob")
    s.report("alice")
    assert s.view("alice")[0] == "ended" and s.view("bob")[0] == "ended"
