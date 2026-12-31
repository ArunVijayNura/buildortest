import numpy as np
import pandas as pd
import pytest

from buildortest.plan import DEFAULT, chance, learn, likely_impact, plan, score
from buildortest.simulate import CAPACITY, _team, make_ideas, quarter, rules


def ideas(**change):
    base = {"idea": "A", "reach": 10.0, "impact": 1.5, "confidence": 80, "effort": 10.0, "test_weeks": 1.0}
    return pd.DataFrame([base | change])


def test_rice_is_the_usual_formula():
    assert score(ideas()).loc[0, "rice"] == pytest.approx(10 * 1.5 * 0.8 / 10)


def test_build_and_test_values_by_hand():
    r = score(ideas()).loc[0]
    value, weeks, yes = 10 * 1.0, 13.0, 0.35 * 0.8 + 0.65 * 0.15
    assert r["build_now"] == pytest.approx(0.35 * value / weeks)
    assert r["test_first"] == pytest.approx(0.35 * 0.8 * value / (1 + yes * weeks))
    assert r["win_after_yes"] == pytest.approx(0.28 / yes)


def test_the_break_even_point_is_exact():
    limit = score(ideas()).loc[0, "test_pays_below"]
    at = score(ideas(test_weeks=limit)).loc[0]
    assert at["build_now"] == pytest.approx(at["test_first"])
    assert score(ideas(test_weeks=limit * 0.9)).loc[0, "step"] == "Test first"
    assert score(ideas(test_weeks=limit * 1.1)).loc[0, "step"] == "Build now"


def test_small_builds_skip_the_test():
    assert score(ideas(effort=1.0)).loc[0, "step"] == "Build now"


def test_a_coin_flip_test_is_never_worth_it():
    from dataclasses import replace

    record = replace(DEFAULT, yes_if_good=0.5, yes_if_bad=0.5)
    assert (score(make_ideas(np.random.default_rng(1), 50), record)["step"] == "Build now").all()


def test_high_guesses_shrink_the_most():
    a, b = likely_impact(pd.Series([1.5, 6.0]), DEFAULT)
    assert a == pytest.approx(1.0) and b / a < 6.0 / 1.5


def test_learns_from_the_track_record():
    past = make_ideas(np.random.default_rng(2), 5000)
    r = learn(past)
    assert np.average(list(r.win_rate.values()), weights=past["confidence"].value_counts().sort_index()) == pytest.approx(0.33, abs=0.03)
    assert r.win_rate[100] > r.win_rate[50] and 0.4 < r.trust < 0.75 and r.overrun > 1


def test_a_short_track_record_uses_safe_defaults():
    past = make_ideas(np.random.default_rng(2), 4).assign(measured=0.0)
    r = learn(past)
    assert (r.size, r.trust) == (DEFAULT.size, DEFAULT.trust) and all(0 < v < 0.5 for v in r.win_rate.values())


def test_closest_confidence_level_is_used():
    assert chance(60, DEFAULT) == DEFAULT.win_rate[50] and chance(95, DEFAULT) == DEFAULT.win_rate[100]


def test_the_plan_fits_the_quarter():
    out = plan(make_ideas(np.random.default_rng(3), 40), 30)
    assert out["planned_weeks"].sum() <= 30 and (out.loc[out["step"] == "Not this quarter", "planned_weeks"] == 0).all()


@pytest.mark.parametrize(
    "table, message",
    [
        (ideas().drop(columns="effort"), "Missing columns: effort"),
        (ideas(effort=0), "above zero"),
        (ideas(confidence=200), "between 1 and 100"),
        (ideas(reach=None), "needs a number"),
    ],
)
def test_bad_input_gives_a_clear_error(table, message):
    with pytest.raises(ValueError, match=message):
        score(table)


def test_no_rule_uses_more_weeks_than_the_quarter_has():
    rng = np.random.default_rng(5)
    record, table = learn(make_ideas(rng, 30)), make_ideas(rng, 30)
    for order, test in rules(table, record).values():
        q = quarter(table, order, test, np.random.default_rng(1), 0.8, 0.15)
        assert q["built"] + q["tested"] <= CAPACITY + 1e-9 and q["wasted"] <= q["built"]


def test_perfect_knowledge_wastes_nothing_and_wins_on_average():
    rows = pd.DataFrame([r for s in range(60) for r in _team(("Main", s))])
    mean = rows.groupby("rule")[["gain", "wasted"]].mean()
    assert mean.loc["Perfect knowledge", "wasted"] == 0 and mean["gain"].idxmax() == "Perfect knowledge"


def test_testing_first_cuts_waste():
    rows = pd.DataFrame([r for s in range(100) for r in _team(("Main", s))])
    mean = rows.groupby("rule")["wasted"].mean()
    assert mean["BuildOrTest"] < 0.5 * mean["RICE"]
