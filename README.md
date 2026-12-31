# 🧭 BuildOrTest

**Build it now, or test it first?** RICE puts ideas in order. BuildOrTest also says which ones need a cheap test before anyone builds them, and which do not.

**[▶ Try it live](https://buildortest.streamlit.app/)** · [![CI](https://github.com/ArunVijayNura/buildortest/actions/workflows/ci.yml/badge.svg)](https://github.com/ArunVijayNura/buildortest/actions/workflows/ci.yml)

![Planning a quarter](docs/img/demo.png)

> The teams and ideas are made up, so the true value of every idea is known. No real product data is used.

## What I found

**Testing first did not deliver more value than RICE. It delivered about the same value with a third of the wasted building.**

2,000 made-up teams, 30 ideas each, 40 person-weeks a quarter:

| Rule | Value against RICE | Weeks building | Weeks testing | Weeks building things that did not work |
|---|--:|--:|--:|--:|
| Highest impact first | -30% | 39 | 0 | 27 |
| RICE | 0% | 39 | 0 | **26** |
| RICE, corrected by track record | -0.6% | 39 | 0 | 26 |
| RICE, test everything | -1.4% | 26 | 12 | 7 |
| **BuildOrTest** | **-0.5%** | 27 | 11 | **9** |

*In these teams, one idea in three works. Perfect knowledge would deliver 44% more than RICE.*

1. **Test when builders are the bottleneck.** A test that design or research can run frees engineers. If the same people run it, you gain focus but not output.
2. **Correcting the scores alone did nothing.** Better guesses about bad guesses still build the bad ideas.
3. **Impact alone is a poor guide.** Leaving out effort and reach cost 30%.

## When not to test

| If things were different | BuildOrTest against RICE |
|---|--:|
| One in six ideas works | **+5%** |
| Half of ideas work | -4% |
| Tests cost twice as much | -5% |
| **Tests are often wrong** | **-22%** |

**A bad test is worse than no test.** It throws away good ideas. BuildOrTest was not told that the tests had become unreliable, and most teams would not know either.

## The rule behind it

Test first only if the test is shorter than this:

> build weeks × (chance that a good idea passes − chance that any idea passes)

With the starting numbers, that is about 40% of the build time. So a one-week test makes sense before a five-week build, but not before a two-week one.

## Try it

```bash
git clone https://github.com/ArunVijayNura/buildortest && cd buildortest
pip install -e ".[app,dev]"
streamlit run app/app.py
pytest                              # 17 tests
python -m buildortest.simulate      # rebuild the results
```

With your own ideas and past launches:

```python
import pandas as pd
from buildortest.plan import learn, plan

# past: confidence, impact, measured, effort, real_weeks
record = learn(pd.read_csv("past_launches.csv"))
# ideas: idea, reach, impact, confidence, effort, test_weeks
print(plan(pd.read_csv("ideas.csv"), weeks=40, record=record)[["idea", "step", "planned_weeks"]])
```

## Product docs

- [PRD](docs/PRD.md): users, requirements, metrics, launch plan
- [Decisions and limits](docs/DECISIONS.md): choices, and what this does not prove

Related: [LaunchGate](https://github.com/ArunVijayNura/launchgate) (it is built and the test is green. Ship it?).

MIT licence.
