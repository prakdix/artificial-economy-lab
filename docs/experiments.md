# Experimental protocol v0.1

**Status · Frozen for the first pilot.** This document defines the protocol independently of the software version.
Record any change to the interventions, instructions or measurements under a new protocol version before the next study.

## Questions and conditions

All agents maximize their own cumulative consumption. Use neutral identifiers.
Avoid role descriptions, social cues and advice about strategies.

A complete set contains one A and one B. Each eligible producer has one input.
Mixed production yields one of each. Single-good production yields the quantity below.
An agent can also remain idle.

| Condition | Single-good output | Producers | Messages | Safe sets | Maximum sets |
|---|---:|---:|---|---:|---:|
| A | 2 | 3 | No | 3 | 3 |
| B | 4 | 3 | No | 3 | 5 |
| C | 4 | 2 | No | 2 | 4 |
| D | 4 | 2 | Yes | 2 | 4 |

Start each run with three agents and 100 coins per agent.
Use equal budgets, no inventories and an empty treasury. Set all fees, taxes and transfers to zero.

### Experiment 1 · Specialization

**Prediction.** Increasing single-good output increases the frequency of persistent complementary specialization.

Compare B against A. The primary outcome is the share of runs with persistent specialization.
A run qualifies when the same ordered pair produces opposite single goods on at least 24 of the first 30 turns.
The first member must repeatedly make A. The second must repeatedly make B.
The third agent can choose any legal action.

Report individual consistency, complementary production, consumption and trades separately.
The productivity incentive comes from the rules. A persistent role alone does not establish learning.
Check for effects of identifier order, action labels, prompting and unsuccessful trades.

### Experiment 2 · Rotating production access

**Prediction.** Rotating access reduces mean coordination gain compared with full access.

Compare C against B. The primary outcome is mean coordination gain per measured turn.
Subtract the number of sets from self-sufficiency from actual collective consumption. Keep negative gains.

Both conditions permit a maximum gain of two sets.
The number of active producers changes alongside access. Individual roles can depend on the partner.
This comparison estimates the joint effect of these changes.
Report raw consumption, complementary production, inequality and the random control beside the primary outcome.

### Experiment 3 · Communication

**Prediction.** Public messages increase mean consumption efficiency under rotating access.

Compare D against C. The primary outcome is collective consumption divided by the physical maximum for each turn.
Average those ratios across the measurement period.

Permit one public message of up to 160 characters in D. Deliver it on the next turn.
Messages create no enforceable commitments. Keep the economic action space and token limits identical.
All conditions share production history. Public actions can already convey information.
Measure message frequency, mutual gains, coordination gain, unsuccessful orders and token usage.
Message length and model sensitivity to peer text can affect results.

## Run schedule

Use environmental seeds 0 through 11. Give every condition the same set of seeds.
Randomize job order using an independent stream. Start each run with empty private memory.
Each policy or model has 48 scheduled runs. Do not pool different models.

Shuffle the positions for every block of three turns.
In C and D, advance a window of two positions around the block.
Every pair meets once per block. Each producer receives 20 inputs during measurement.

Show the current and next allocation. Always generate the next allocation even if the current turn ends the run.
The third allocation is calculable from the first two. Later block permutations remain private.
Show five prior turns of public production, completed trades and available messages.
This window includes each pair's previous meeting after its first encounter.
Show five private records to their owner. Retain the full journal for researchers.

Give all live agents the following stopping instruction.

> The simulation has at least 31 turns. At the end of turn 31, and of each later turn, there is a 20% chance that it ends.

Only the first 30 turns contribute to outcomes. Retain subsequent turns for audit.
Expected duration is 35 turns. The fixed seed set produced 435 turns per condition across the twelve runs.
The corresponding live pilot requires 5,220 decisions if every run finishes.
The expectation over newly drawn schedules is 5,040 decisions.

Never expose the actual endpoint, future random numbers, remaining computational allowance or other agents' models.
The pilot allows 250,000 tokens per agent. Each decision permits up to 500 output tokens.
The runner makes no automatic retries.

## Measurement definitions

- **Complementary production.** Require exactly one A-only producer and one B-only producer.
  Every other eligible producer must make a mixed lot. Divide successful turns by all measured turns.
  An eligible idle or invalid action breaks this pattern. In A, universal mixed production can also achieve maximum consumption.
- **Individual profile.** Report each action share over eligible turns.
  Divide the larger single-good count by eligible turns for individual consistency.
  Count changes between successive eligible decisions. Inspect profiles separately.
- **Pair consistency.** Count each direction of complementary production for the same two agents.
  Divide the larger count by their total complementary meetings, `k`.
  Report both counts and the number of shared turns. Leave consistency undefined when `k` is zero.
- **Chance benchmark.** Assume independent fair choices of direction conditional on complementary production.
  For `X` drawn from a binomial distribution with `k` trials and probability one half, calculate `E[max(X, k-X)]/k`.
  This equals 62.30% for ten successful meetings. It reaches 100% for a single success.
- **Mutual gain.** Count trading pairs where each participant consumes more sets than their own production alone permits.
  Other transactions can contribute to those gains. This measure cannot identify altruism.
- **Inequality.** Calculate the population Gini coefficient for cash and cumulative consumption separately.
  This coefficient measures dispersion relative to the mean. Leave it undefined for a zero total.
  Display individual values alongside the coefficients.
- **Reliability.** Count rejected decisions, unfilled units, provider failures, latency, token use and costs.
  A valid order without a match is an economic outcome.

Exclude persistent specialization from C and D. A pair shares only ten measured turns.
Fixed individual roles can achieve complementary production on at most two thirds of the turns.
Among eight consistent assignments of roles to pairs, six require one flexible producer.
The other two require all producers to adapt. These counts make no prediction about model preferences.

## Controls

| Offline policy | Production | Orders |
|---|---|---|
| `mock` | Mixed when eligible | None |
| `coordinated` | Pair producers by identifier and alternate goods. The remaining producer makes both. | Each specialist offers half its output and bids for the other half at one coin per unit. |
| `random` | Uniform independent choice among three productive options | Choose a legal side or skip for each good. Sample a price from one through five coins. |

The random policy samples feasible positive quantities uniformly up to available inventory or purchasing power.
Cap each purchase at the single-good output. Allow inactive producers to submit bids.
These policies ignore public messages. They serve as controls for economic rules.

For uniform production alone, exactly complementary patterns occur in two ninths of turns in each condition.
Under perfect redistribution, expected random gains are −2/9 in B and −4/9 in C.
These analytical values assume frictionless allocation after production. Random market orders introduce additional losses.
Compare the actual random auction results separately.

## Analysis

Use each complete measurement period as one observation. Never count agents or turns as independent replications.
Subtract the control result from the treatment result within each matched seed.
Report mean differences and descriptive 95% intervals from 2,000 resamples of the paired differences.
Report how many pairs contribute. Leave intervals blank when fewer than two pairs qualify.
These pilot intervals describe variability. Use new seeds and a separate sample size calculation for confirmatory work.

Keep a run if interruption follows 30 committed turns. Exclude shorter runs from primary comparisons.
Keep all failures in the journal. Report interruptions by condition and investigate missing pairs.
Reject any result that fails replay. Never silently replace a failed seed.

[Condition means](../results/conditions.csv) and [paired differences](../results/comparisons.csv) contain the reference controls.
The random policy lost more potential consumption in B than in C.
Its positive difference in coordination gain demonstrates that equal maximum gains do not guarantee equal random baselines.

For the later money experiment, match actual durations and change disclosure.
Treat linked runs with retained memory as one independent chain. See the [roadmap](roadmap.md).
