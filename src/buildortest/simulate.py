"""Made-up teams whose ideas have a known true value.   python -m buildortest.simulate"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .plan import DEFAULT, TrackRecord, learn, score

CAPACITY = 40.0  # person-weeks in a quarter
WORLDS = {
    "Main": {},
    "Half of ideas work": {"works": 0.5},
    "One in six ideas works": {"works": 0.17},
    "Tests cost twice as much": {"test_cost": 2.0},
    "Tests are often wrong": {"good": 0.65, "bad": 0.35},
}


def make_ideas(rng: np.random.Generator, n: int, works: float = 0.33, test_cost: float = 1.0) -> pd.DataFrame:
    """Teams guess impact with a wide error, and are too hopeful. Confidence only helps a little."""
    true_size = rng.lognormal(0, 0.7, n)  # percent lift if it works
    good = rng.random(n) < works
    # Confident ideas win more often, but by far less than the labels suggest.
    odds = np.where(good[:, None], [0.25, 0.45, 0.30], [0.40, 0.45, 0.15])
    confidence = np.array([rng.choice([50, 80, 100], p=p) for p in odds])
    real_weeks = np.clip(rng.lognormal(1.5, 0.6, n), 1, 20)
    return pd.DataFrame(
        {
            "idea": [f"Idea {i + 1}" for i in range(n)],
            "reach": np.round(rng.lognormal(3.5, 0.8, n), 0) + 1,  # thousand users
            "impact": np.round(true_size * rng.lognormal(0.35, 0.6, n), 2) + 0.01,  # the team's guess
            "confidence": confidence,
            "effort": np.maximum(np.round(real_weeks * rng.lognormal(-0.25, 0.3, n), 1), 0.5),
            "test_weeks": np.round(np.clip(0.15 * real_weeks * rng.lognormal(0, 0.4, n), 0.3, 3) * test_cost, 1),
            "measured": np.where(good, true_size, 0.0),  # a launch that does not work is switched off again
            "real_weeks": real_weeks,
        }
    )


def quarter(ideas: pd.DataFrame, order: pd.Series, test: pd.Series, rng: np.random.Generator, good: float, bad: float) -> dict:
    """Works down the list until the weeks run out. An idea that does not fit is skipped."""
    left, gain, built, wasted, tested = CAPACITY, 0.0, 0.0, 0.0, 0.0
    luck = pd.Series(rng.random(len(ideas)), index=ideas.index)  # the same test luck for each rule
    for i in order:
        r = ideas.loc[i]
        if test[i]:
            if r["test_weeks"] + r["effort"] > left:  # no point in testing what cannot be built this quarter
                continue
            left -= r["test_weeks"]
            tested += r["test_weeks"]
            if luck[i] > (good if r["measured"] > 0 else bad):
                continue
        if r["real_weeks"] > left:
            continue
        left -= r["real_weeks"]
        built += r["real_weeks"]
        gain += r["reach"] * r["measured"]
        wasted += r["real_weeks"] if r["measured"] <= 0 else 0
    return {"gain": gain, "built": built, "wasted": wasted, "tested": tested}


def rules(ideas: pd.DataFrame, record: TrackRecord) -> dict[str, tuple[pd.Series, pd.Series]]:
    s = score(ideas, record)

    def by(col: str) -> pd.Series:
        return s[col].sort_values(ascending=False).index

    never, always = pd.Series(False, s.index), pd.Series(True, s.index)
    return {
        "Highest impact first": (by("impact"), never),
        "RICE": (by("rice"), never),
        "RICE, corrected by track record": (by("build_now"), never),
        "RICE, test everything": (by("rice"), always),
        "BuildOrTest": (by("per_week"), s["test_first"] > s["build_now"]),
    }


def _team(job: tuple) -> list[dict]:
    world, seed = job
    w = {"works": 0.33, "test_cost": 1.0, "good": DEFAULT.yes_if_good, "bad": DEFAULT.yes_if_bad} | WORLDS[world]
    rng = np.random.default_rng(seed)
    record = learn(make_ideas(rng, 30, w["works"]))  # the team's last 30 launches
    ideas = make_ideas(rng, 30, w["works"], w["test_cost"])
    best = ideas.assign(v=ideas["reach"] * ideas["measured"] / ideas["real_weeks"]).sort_values("v", ascending=False)
    never = pd.Series(False, ideas.index)
    rows = [{"rule": "Perfect knowledge", **quarter(ideas, best.index[best["v"] > 0], never, np.random.default_rng(seed), 1, 0)}]
    for name, (order, test) in rules(ideas, record).items():
        rows.append({"rule": name, **quarter(ideas, order, test, np.random.default_rng(seed), w["good"], w["bad"])})
    return [{"world": world, "team": seed, **r} for r in rows]


def main(n: int = 2000, first: int = 200_000) -> pd.DataFrame:
    jobs = [(w, first + i) for w in WORLDS for i in range(n)]
    with ProcessPoolExecutor(4) as pool:
        df = pd.DataFrame([r for rows in pool.map(_team, jobs, chunksize=50) for r in rows])
    rice = df[df["rule"] == "RICE"].set_index(["world", "team"])["gain"]
    df["beats_rice"] = df["gain"] > rice.reindex(pd.MultiIndex.from_frame(df[["world", "team"]])).to_numpy()
    out = df.groupby(["world", "rule"], sort=False)[["gain", "built", "wasted", "tested", "beats_rice"]].mean()
    out["against_rice"] = out["gain"] / out["gain"].xs("RICE", level="rule").reindex(out.index.get_level_values("world")).to_numpy() - 1
    out["wasted_share"] = out["wasted"] / out["built"]
    return out


if __name__ == "__main__":
    result = main()
    print(result.round(3).to_string())
    result.round(4).to_csv(Path(__file__).resolve().parents[2] / "data/results.csv")
