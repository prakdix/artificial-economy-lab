# Roadmap

## Current implementation

Software v0.4.0 includes the following milestones. Protocol v0.1 remains independent.

| Milestone | Evidence |
|---|---|
| Economic rules | Enumerated production limits, conservation tests and deterministic settlement |
| Journal and replay | SQLite snapshots, proposal records and verification of every completed turn |
| Offline experiments | [Three reference policies](../results/conditions.csv) and [paired comparisons](../results/comparisons.csv) |
| Model adapters | Budget checks and simulated HTTP exchanges through both official SDKs |

## Next study · v0.5.0

1. Verify the chosen provider's access, model identifier, price and available spend.
2. Run one small live check outside the pilot sample.
3. Review actual prompts, token counts, invalid decisions and returned model identifiers.
4. Stop if the provider cannot support the frozen protocol.
5. Run the matched pilot with one model and an explicit spending ceiling.
6. Verify each run through replay.
7. Publish aggregate results and the number of interrupted runs.
8. Estimate replication needs before stronger statistical claims.

If a defect changes the research protocol, document the reason before another study.
Keep previous runs and their original protocol identifiers.

## Subsequent experiments

- **Robustness.** Vary neutral identifiers, terminology, prompt wording, population size and initial currency.
- **Synchronized shortages.** Let all agents produce together on 20 of the measured turns. Remove production access during the other ten turns.
  This gives the same total inputs as rotating access. Maximum total consumption changes from 120 to 100 sets.
  Compare gain as a share of the maximum available gain over self-sufficiency.
- **Monetary acceptance.** Match realized durations and vary whether agents know the exact endpoint.
  Cross this intervention with access to direct barter. Give leftover goods a small positive consumption value.
  Test identical purchase offers at different distances from the deadline.
  Distinguish a missing sale order from refusal of a concrete offer.
- **Experience.** Compare fresh starts with retained private history and explicit reflection.
  Treat a chain of linked runs as one observation. Keep model weights fixed.
- **Computation.** Vary the computational budget within one model before comparing different model families.
- **Policy.** Evaluate sales taxes and equal transfers independently.
  Specify ownership, allocation and governance mechanisms before comparing economic systems.
- **Intellectual work.** Separate the initial cost of creating information from the marginal cost of copying it.

Use new protocol versions for these studies. Avoid claims about general intelligence or human societies from these simulations.
