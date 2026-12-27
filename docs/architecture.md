# Architecture

A single Python process owns the simulation. An agent proposes a decision from its observation.
Only the engine can change economic state. SQLite holds the local research journal.

```mermaid
flowchart LR
  Y[YAML] --> R[Runner]
  R --> O[Private observation]
  O --> P[Offline or live provider]
  P --> D[Decision validator]
  D --> E[Production and market]
  E --> C[Consumption and metrics]
  C --> J[(SQLite)]
  C --> R
  J --> V[Replay]
  V --> D
```

## Interfaces

The CLI validates YAML with Pydantic. The reference configuration is [pilot.yaml](../configs/pilot.yaml).
A single run accepts provider, seed and condition overrides.
The benchmark and pilot commands construct the frozen matrix directly.
Changing the example file does not change the matrix.

| Setting | Meaning |
|---|---|
| `agents`, `initial_currency` | Agent count and either one opening balance or a list in initial identity order |
| `condition`, `eligible`, `output`, `communication` | Protocol condition and optional overrides for custom scenarios |
| `seed`, `order` | Environmental seed and fixed, rotating or shuffled priority |
| `production_cost` | Treasury charge for each productive action |
| `transaction_cost` | Buyer fee per unit |
| `tax_basis_points` | Seller tax per fill. One basis point equals 0.01%. |
| `basic_income` | Equal transfer per turn subject to available treasury funds |
| `measured_turns`, `first_stop_check`, `stop_percent` | Measurement window, earliest stopping check and stopping probability |
| `history`, `memory` | Public and private context lengths |
| `provider`, `model` | Decision source and optional supported model identifier |
| `token_limit`, `max_output_tokens` | Per-agent allowance or list of allowances, and maximum output per decision |

`econlab validate` reports whether a configuration retains the frozen economic design.
Custom scenarios require separate interpretation. Physical capacity can exceed affordable production under positive costs.

A provider implements `decide(observation, remaining_tokens, remaining_nano)`.
Only the adapter sees the budgets. It returns a proposal, raw response, usage and failure status.
The provider receives a separate copy of the observation. The model receives no executable tools.

An example decision from a producer with four units of A follows.

```json
{
  "produce": "A",
  "orders": [
    {"good": "A", "side": "sell", "quantity": 2, "price": 1},
    {"good": "B", "side": "buy", "quantity": 2, "price": 1}
  ],
  "message": "",
  "note": "Check the previous trade at the next turn."
}
```

The model can choose `A`, `B`, `both` or `idle`.
The local validator rejects extra fields, invalid types, excess orders, unauthorized messages and insufficient resources.
An invalid proposal becomes an idle decision. Record the failure separately from voluntary inactivity.

## Turn sequence

1. Generate current and next allocations, priority and the private stopping decision.
2. Collect independent decisions from the same opening state.
3. Validate all proposals before settlement.
4. Charge production costs and create goods for valid producers.
5. Clear purchase and sale orders separately for each good.
6. Transfer treasury funds equally.
7. Consume complete sets and discard remaining goods.
8. Record outcomes and metrics in one SQLite transaction.
9. Apply the stopping decision after the turn commits.

Use separate deterministic random streams for identities, goods, allocations, priority, stopping and baseline behaviour.
Seed each stream from its name and relevant coordinates.
A change in message count cannot move the stopping decision.

### Settlement

Agents can place one order per good. Quantities and prices must be positive integers.
Reserve the full cost of production, maximum purchases and buyer fees from opening cash.
A sale cannot finance a purchase on the same turn. Reserve sales from current production.

Match the highest bid with the lowest compatible asking price.
Use the configured priority to resolve ties. Orders can fill partially.
Round the midpoint price down to a whole coin.
Round seller taxes down on each fill. Transfer charges to the treasury.

Pay the same amount to all agents up to the requested basic income.
Keep indivisible remainders in the treasury. Reject a settlement with negative inventory or cash.
Total currency across agents and the treasury must equal initial currency.

## Research journal

| Table or view | Contents |
|---|---|
| `experiments` | Run and suite identifiers, protocol, engine version, source fingerprint, configuration, status and summary |
| `agents` | Identity, initial cash and computational allowance |
| `turns` | Allocation, priority, termination decision, settlement and measurements |
| `snapshots` | Opening state and each subsequent state with a checksum |
| `decisions` | Observations, responses, proposed and executed actions, rejection reasons, model and usage |
| `events`, `transactions` | Ordered production, sales, unfilled orders, transfers and consumption |
| `memory`, `prompts` | Private entries and the instructions and observation for each decision |
| `metrics`, `inference_usage` | Turn measurements and individual model calls |

The views expose data from the tables. The engine stores the complete journal even when agents see only recent records.
The live response record includes the provider request, schema, model output, rate assumptions and library version.
One billion cost units equal one US dollar.

An interrupted turn retains any collected responses. It cannot change committed economic state.
An unexpected process exit can leave a run marked `running`. Inspect it separately before analysis.

### Replay and rerun

Replay reads recorded proposals and schedules. It validates the observation, rejection, executed action, settlement, metrics and state checksum at each turn.
The final summary must also match. Use the same engine version and Python environment for reproduction.

A rerun uses the recorded configuration and creates a new identifier.
Provider inference can vary. A seed controls environmental randomness only.

Keep the database local. Exported CSV files can contain model text, private memory and untrusted messages.
Use a CSV reader that treats text as data. Share only reviewed, aggregate results.
