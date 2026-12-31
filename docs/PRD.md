# PRD: BuildOrTest

## Problem

Roadmap scores look exact, but they are built on guesses. A team ranks ideas, builds from the top, and learns months later that many of them changed nothing. A cheap test could have shown that earlier. But testing everything is slow too, and nobody has a rule for when to stop.

## Users

| User | What they need |
|---|---|
| **Product manager** | A plan for the quarter that says build, test or wait, with a reason |
| **Engineering lead** | Fewer weeks spent on things that get switched off |
| **Product leader** | A view of how good the team's guesses really are |

*These are starting assumptions. The first step for a real version is to collect a team's last 20 launches.*

## Requirements

| # | Requirement | Priority |
|---|---|---|
| 1 | Keep RICE inputs, so teams do not start again | Must |
| 2 | Say build now, test first or not this quarter for each idea | Must |
| 3 | Show the longest test that is still worth running | Must |
| 4 | Learn from past launches: win rate, size and time overrun | Must |
| 5 | Let teams set how reliable their tests are | Must |
| 6 | Fit the plan to the weeks the team has | Must |
| 7 | Separate weeks by role, so design time and engineering time are not mixed | Next |
| 8 | Measure test reliability from past tests | Next |

**Not in scope:** work that must be done, such as legal or security fixes. Take those weeks out first.

## Metrics

- **North star:** share of build weeks spent on launches that moved their target number.
- **Input:** share of large builds that had a test first.
- **Guardrails:** value delivered each quarter; good ideas dropped after a failed test.

## Launch plan

1. **Look back.** Score last year's roadmap and compare with what happened.
2. **One team, one quarter.** Use it only for builds longer than four weeks.
3. **Check the tests.** Build two or three ideas that failed their test. If they work, the tests are not good enough.
4. **Stop rule:** if more than one in three good ideas is being thrown away, go back to RICE and fix the tests first.
