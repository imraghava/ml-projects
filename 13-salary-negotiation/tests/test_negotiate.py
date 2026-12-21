import json

import pytest

from negotiate import api
from negotiate.coach import advise, estimate
from negotiate.employer import ROUNDS, Negotiation, walk_chance
from negotiate.experiments import coach_accuracy, compare_strategies
from negotiate.scenarios import SCENARIOS, get
from negotiate.strategies import STRATEGIES, play

SC = get("swe-offer")


@pytest.mark.parametrize("seed", range(40))
@pytest.mark.parametrize("sc", SCENARIOS, ids=lambda s: s.id)
def test_opening_is_within_the_scenario_range(sc, seed):
    neg = Negotiation.start(sc, seed)
    share = neg.offers[0] / neg.hidden.limit
    assert sc.open_low - 0.015 <= share <= sc.open_high
    assert sc.low <= neg.hidden.limit <= sc.high
    assert neg.offers[0] > sc.fallback  # the first offer always beats walking away


def test_plan_rises_and_stays_within_the_limit():
    for seed in range(30):
        neg = Negotiation.start(SC, seed)
        plan = [neg.planned(t) for t in range(ROUNDS + 1)]
        assert plan == sorted(plan)
        assert plan[-1] == neg.ceiling() <= neg.hidden.limit


def test_same_seed_same_negotiation():
    a = play(Negotiation.start(SC, 11), STRATEGIES["coach"][1])
    b = play(Negotiation.start(SC, 11), STRATEGIES["coach"][1])
    assert a.summary() == b.summary() and [e.text for e in a.events] == [e.text for e in b.events]


def test_ask_within_the_limit_is_never_punished():
    for seed in range(30):
        neg = Negotiation.start(SC, seed)
        while not neg.done and not neg.is_final:
            neg.ask(neg.hidden.limit)
        assert neg.outcome == "deal" and neg.salary == neg.hidden.limit


def test_far_over_the_limit_always_walks():
    assert walk_chance(100, 100) == 0
    assert walk_chance(101, 100) == pytest.approx(0.15 + 0.85 * 1 / 15)
    assert walk_chance(116, 100) == 1.0
    for seed in range(20):
        neg = Negotiation.start(SC, seed)
        neg.ask(int(neg.hidden.limit * 1.2))
        assert neg.outcome == "walked" and neg.salary == SC.fallback


def test_words_tell_the_truth():
    for seed in range(40):
        neg = Negotiation.start(SC, seed)
        if neg.planned(1) >= neg.hidden.limit - 2000:
            continue
        neg.ask(neg.hidden.limit - 1000)
        assert neg.hints[-1] == (neg.hidden.limit - 1000, "within")


def test_final_offer_needs_accept_or_decline():
    neg = Negotiation.start(SC, 3)
    while not neg.is_final and not neg.done:
        neg.ask(neg.hidden.limit + 1000)
    if not neg.done:
        with pytest.raises(ValueError):
            neg.ask(neg.hidden.limit)
        neg.decline()
        assert neg.salary == SC.fallback


def test_belief_is_a_distribution_that_covers_the_truth():
    for seed in range(20):
        neg = Negotiation.start(SC, seed)
        b = estimate(SC, neg.offers, neg.hints)
        assert sum(b.weights.values()) == pytest.approx(1.0)
        assert b.quantile(0.0) - 2000 <= neg.hidden.limit <= b.quantile(1.0) + 2000


def test_above_budget_words_lower_the_estimate():
    neg = Negotiation.start(SC, 5, style="steady")
    ask = neg.hidden.limit + 1000
    before = estimate(SC, neg.offers, neg.hints).prob_at_least(ask)
    neg.ask(ask)
    if neg.outcome != "walked":
        after = estimate(SC, neg.offers, neg.hints).prob_at_least(ask)
        assert after < 0.1 < before


def test_advice_is_sensible():
    for seed in range(15):
        neg = Negotiation.start(SC, seed)
        while not neg.done and not neg.is_final:
            adv = advise(neg)
            assert adv.ask >= neg.current_offer
            assert all(adv.ask < a for a, h in neg.hints if h == "above")
            assert 0 <= adv.p_within <= 1 and 0 <= adv.walk_risk <= 1
            if adv.ask == neg.current_offer:
                neg.accept()
            else:
                neg.ask(adv.ask)


def test_coach_beats_simple_rules():
    rows = {r["strategy"]: r for r in compare_strategies(games_per_scenario=40, seed0=77)}
    coach = rows["coach"]["share_of_limit"]
    for other in ("accept_first", "ten_percent", "split", "anchor_high"):
        assert coach > rows[other]["share_of_limit"]


def test_coach_range_is_roughly_calibrated():
    acc = coach_accuracy(games_per_scenario=50, seed0=900)
    first = acc["rounds"][0]
    assert 0.70 <= first["range80_coverage"] <= 0.92
    assert first["mean_abs_error_pct"] < acc["rule_of_thumb_error_pct"]


def test_json_api_round_trip():
    scenarios = json.loads(api.list_scenarios())
    assert [s["id"] for s in scenarios] == [s.id for s in SCENARIOS]
    st = json.loads(api.new_game("nurse-offer", 4))
    assert st["coach"]["advice"]["ask"] >= st["offer"]
    assert sum(b["p"] for b in st["coach"]["hist"]) == pytest.approx(1.0)
    p = json.loads(api.preview(st["id"], st["offer"] + 3000))
    assert 0 <= p["p_within"] <= 1
    st = json.loads(api.move(st["id"], "accept"))
    assert st["done"] and st["summary"]["salary"] == st["offers"][0]
