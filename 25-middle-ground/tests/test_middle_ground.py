import json
from types import SimpleNamespace

from middle_ground.examples import EXAMPLES
from middle_ground.perspective import acceptable, fallback, generate
from middle_ground.redact import scrub
from middle_ground.safety import screen
from middle_ground.store import Store

LONG = " ".join(["word"] * 30)


# ---------------------------------------------------------------- privacy scrub
def test_scrub_contacts():
    t, found = scrub("Email me at jo.smith+x@mail.com or call +1 (312) 555-0199, see www.example.com and @jojo99")
    assert "@mail" not in t and "555" not in t and "example.com" not in t and "@jojo99" not in t
    assert {"email address", "phone number", "link", "social handle"} <= set(found)


def test_scrub_names_but_not_common_words():
    t, found = scrub("Last Saturday my sister Priya came over. I told Mom that Priya and Daniel were late again.")
    assert "Priya" not in t and "Daniel" not in t
    assert "Saturday" in t and "Mom" in t and t.startswith("Last")
    assert "possible names" in found


def test_scrub_address_and_numbers():
    t, _ = scrub("He lives at 42 Maple Grove Road and his account is 12345678.")
    assert "Maple" not in t and "12345678" not in t and "[address]" in t


def test_scrub_keeps_plain_text():
    text = "my friend and I argue about chores every week. she thinks I do less."
    assert scrub(text) == (text, [])


# ---------------------------------------------------------------- safety screen
def test_crisis_is_kept_back_with_resources():
    s = screen("Honestly some days I want to die and nobody notices. " + LONG, "She says I am dramatic and moody.")
    assert not s.ok and s.reason == "crisis" and "988" in s.message and "findahelpline.com" in s.message


def test_harm_is_kept_back():
    for text in ["When we argue he hits me and then says sorry. ", "She won't let me see my own bank card. ",
                 "He threatened to kill the dog if I left. "]:
        s = screen(text + LONG, "He says I provoke him every time.")
        assert not s.ok and s.reason == "harm", text
        assert "1-800-799-7233" in s.message


def test_short_or_fine():
    assert screen("too short", "also short").reason == "too_short"
    assert screen(EXAMPLES[0]["teller"], EXAMPLES[0]["other"]).ok


def test_all_examples_pass_the_screen_and_have_no_names():
    for ex in EXAMPLES:
        assert screen(ex["teller"], ex["other"]).ok, ex["title"]
        assert "[name]" not in scrub(ex["teller"])[0], ex["title"]


# ---------------------------------------------------------------- store
def test_store_replays_its_log(tmp_path):
    st = Store(tmp_path)
    s = st.add("Work", "t", "a " * 30, "b " * 12, "q?")
    assert s.status == "waiting" and st.live() == []
    assert not st.lean(s.id, "teller")  # no leaning on waiting stories
    st.set_status(s.id, "live")
    assert st.lean(s.id, "teller") and st.lean(s.id, "both") and st.lean(s.id, "teller")
    assert not st.lean(s.id, "nonsense")
    st.set_read(s.id, "a read")
    again = Store(tmp_path)  # a restart reads the same log back
    s2 = again.stories[s.id]
    assert s2.leans == {"teller": 2, "both": 1, "other": 0} and s2.read == "a read" and s2.status == "live"
    assert s2.shares() == {"teller": 67, "both": 33, "other": 0}
    assert len(list(tmp_path.glob("*.jsonl"))) == 1


def test_story_numbers_keep_counting(tmp_path):
    st = Store(tmp_path)
    a = st.add("Work", "a", "x", "y", "q")
    b = st.add("Work", "b", "x", "y", "q", status="kept_back")
    assert (a.number, b.number) == (1, 2) and st.waiting() == [a]


# ---------------------------------------------------------------- the middle-ground read
GOOD = ("**What the teller may be feeling**\nWorried about being let down again, and perhaps guilty for saying no.\n\n"
        "**What the other person may be feeling**\nHurt that the past still counts, and eager to prove he has grown.\n\n"
        "**Where they already agree**\nBoth want him to have a stable job and both care about trust between them.\n\n"
        "**One small step**\nThey could talk about other ways to help with the car, such as a smaller loan he pays back monthly.")


class Fake:
    def __init__(self, text):
        self.text = text

    def chat_completion(self, **kw):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.text))])


class Broken:
    def chat_completion(self, **kw):
        raise RuntimeError("down")


def story():
    return SimpleNamespace(category="Family", title="t", teller="a", other="b", question="q")


def test_good_read_is_kept():
    assert acceptable(GOOD)
    assert generate(story(), Fake(GOOD))[0] == GOOD


def test_verdicts_labels_and_bad_shapes_are_replaced():
    for bad in [GOOD + "\nIn the end, the teller is right.", GOOD.replace("Hurt", "Toxic and hurt"),
                GOOD + " He is a narcissist.", "Too short.", GOOD.replace("**Where they already agree**", "")]:
        read, source = generate(story(), Fake(bad))
        assert source == "template" and read == fallback(story())


def test_model_errors_fall_back(monkeypatch):
    assert generate(story(), Broken())[1] == "template"
    monkeypatch.delenv("HF_TOKEN", raising=False)
    assert generate(story())[1] == "template"
    assert acceptable(fallback(story()))


def test_log_lines_are_json(tmp_path):
    st = Store(tmp_path)
    st.add("Work", "t", "x", "y", "q")
    for line in next(tmp_path.glob("*.jsonl")).read_text().splitlines():
        json.loads(line)
