"""Build now, test first or skip? Corrects each estimate with the team's own track record, then ranks by value per week."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

NEEDED = ["idea", "reach", "impact", "confidence", "effort", "test_weeks"]


@dataclass
class TrackRecord:
    """What happened to past launches, by how confident the team was."""

    win_rate: dict  # confidence -> share of launches that worked
    typical: float  # for launches that worked: the usual guess
    size: float  # for launches that worked: the usual measured impact
    trust: float  # 1 means a guess twice as high really is twice as good; 0 means guesses say nothing about size
    overrun: float  # real weeks divided by planned weeks
    yes_if_good: float = 0.8  # how often a small test says yes for an idea that works
    yes_if_bad: float = 0.15  # and for one that does not


# Used when a team has no record. These are assumptions, not industry facts.
DEFAULT = TrackRecord({50: 0.25, 80: 0.35, 100: 0.5}, 1.5, 1.0, 0.6, 1.3)


def learn(past: pd.DataFrame) -> TrackRecord:
    """Columns: confidence, impact (the estimate), measured (0 or less if it did not work), effort, real_weeks."""
    won = past["measured"] > 0
    overall = (won.sum() + 1) / (len(past) + 3)
    rates = {}
    for c in (50, 80, 100):
        m = past["confidence"] == c
        rates[c] = float((won[m].sum() + 4 * overall) / (m.sum() + 4))  # small samples lean on the overall rate
    overrun = float(past["real_weeks"].sum() / past["effort"].sum())
    if won.sum() < 3:
        return TrackRecord(rates, DEFAULT.typical, DEFAULT.size, DEFAULT.trust, overrun)
    guess, real = np.log(past.loc[won, "impact"].to_numpy()), np.log(past.loc[won, "measured"].to_numpy())
    # The slope of real size on guessed size. With few wins it leans on the default, as if five more launches said so.
    spread = float(((guess - guess.mean()) ** 2).sum())
    together = float(((guess - guess.mean()) * (real - real.mean())).sum())
    trust = float(np.clip((together + 5 * 0.7 * DEFAULT.trust) / (spread + 5 * 0.7), 0, 1))
    return TrackRecord(rates, float(np.exp(guess.mean())), float(np.exp(real.mean())), trust, overrun)


def likely_impact(guess: pd.Series, record: TrackRecord) -> pd.Series:
    """What a guess usually turns into when the idea works. Very high guesses shrink the most."""
    return record.size * (guess / record.typical) ** record.trust


def check(ideas: pd.DataFrame) -> pd.DataFrame:
    if gone := [c for c in NEEDED if c not in ideas]:
        raise ValueError(f"Missing columns: {', '.join(gone)}.")
    numbers = ideas[NEEDED[1:]].apply(pd.to_numeric, errors="coerce")
    if numbers.isna().any().any():
        raise ValueError("Every idea needs a number in each column.")
    if (numbers[["reach", "effort", "test_weeks"]] <= 0).any().any() or (numbers["impact"] < 0).any():
        raise ValueError("Reach, effort and test weeks must be above zero, and impact cannot be negative.")
    if not numbers["confidence"].between(1, 100).all():
        raise ValueError("Confidence must be between 1 and 100.")
    return ideas.assign(**numbers)


def chance(confidence: float, record: TrackRecord) -> float:
    """Win rate for the closest confidence level."""
    return record.win_rate[min(record.win_rate, key=lambda c: abs(c - confidence))]


def score(ideas: pd.DataFrame, record: TrackRecord = DEFAULT) -> pd.DataFrame:
    """Value per week of building now, and of testing first and building only if the test says yes."""
    df = check(ideas).copy()
    df["rice"] = df["reach"] * df["impact"] * df["confidence"] / 100 / df["effort"]
    df["win"] = [chance(c, record) for c in df["confidence"]]
    df["weeks"] = df["effort"] * record.overrun
    df["value"] = df["reach"] * likely_impact(df["impact"], record)  # if it works
    df["build_now"] = df["win"] * df["value"] / df["weeks"]
    df["yes"] = df["win"] * record.yes_if_good + (1 - df["win"]) * record.yes_if_bad
    df["test_first"] = df["win"] * record.yes_if_good * df["value"] / (df["test_weeks"] + df["yes"] * df["weeks"])
    df["test_pays_below"] = record.yes_if_good * df["weeks"] - df["yes"] * df["weeks"]  # a test longer than this is not worth it
    df["step"] = ["Test first" if t > b else "Build now" for t, b in zip(df["test_first"], df["build_now"], strict=True)]
    df["per_week"] = df[["build_now", "test_first"]].max(axis=1)
    df["win_after_yes"] = df["win"] * record.yes_if_good / df["yes"]
    return df


def plan(ideas: pd.DataFrame, weeks: float, record: TrackRecord = DEFAULT) -> pd.DataFrame:
    """Fills the quarter from the best idea down. A tested idea takes its test weeks plus its likely build weeks."""
    df = score(ideas, record).sort_values("per_week", ascending=False, ignore_index=True)
    left, steps, used = weeks, [], []
    for r in df.itertuples():
        need = r.test_weeks + r.yes * r.weeks if r.step == "Test first" else r.weeks
        fits = need <= left
        steps.append(r.step if fits else "Not this quarter")
        used.append(need if fits else 0.0)
        left -= need if fits else 0
    return df.assign(step=steps, planned_weeks=used)
