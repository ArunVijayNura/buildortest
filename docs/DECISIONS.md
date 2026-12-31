# Decisions and limits

## Decisions

**It keeps RICE.** RICE did well here, and teams already know it. The new part is the choice between building and testing.

**The answer is value for each week of work.** A tested idea costs its test, plus the build weeks times the chance that the test says yes.

**Past launches correct the guesses.** Confidence becomes a real win rate, and very high guesses shrink the most. Small records lean on default values.

**I published a tie.** The tool matches RICE on value and does not beat it. I kept the result, because the drop in wasted work is the useful part.

## What changed while building it

- At first, teams in the simulation tested ideas they had no time left to build. No real team would, so I fixed it.
- The first version cut every guess by the same share. That cannot change the order of ideas, so I added the rule that high guesses shrink more.
- After these changes I scored all rules again on 2,000 new teams. BuildOrTest was still level with RICE.

## How it was tested

- In the main test, 33% of ideas work. Guesses are too hopeful, confident ideas win only a little more often, and builds run over plan.
- A test costs about 15% of the build. It says yes to 80% of good ideas and 15% of bad ones.
- Each team learns from 30 past launches, then plans 30 new ideas.
- Every rule gets the same ideas and the same test luck. All results: [results.csv](../data/results.csv).

## What this does not prove

- **All of these numbers are my assumptions.** The five tests show how much the answer moves.
- **A launch that does not work costs only its build time here.** If yours can hurt users, testing first is worth more than this shows.
- **Weeks are all the same kind.** In practice, a researcher's week does not cost an engineer's week.
- Ideas do not depend on each other, and nothing carries over to the next quarter.
- In four of the five tests, the tool knows exactly how reliable its tests are. Real teams have to guess.
- Tests only say yes or no. A good test also improves the idea.
