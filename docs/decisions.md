# Decisions and assumptions

## Protocol

Use protocol v0.1 for the first study. Record the software version separately.
Keep the three agents economically identical at initialization. Apply the same personal consumption objective to each.
Avoid identity descriptions that suggest a profession or social obligation.

Use two complementary goods. Perishable output permits exact per-turn benchmarks.
This excludes inventory management, durable investment and intertemporal speculation.
The price rule and the expiry rule can affect behaviour. Hold them fixed across conditions.

Use simultaneous observations. Break auction ties through a separate priority order.
Randomize access in balanced blocks to limit persistent advantages.
The third allocation can be inferred. Agents receive explicit descriptions of the stopping rule.

Keep individual private notes and public history separate.
Use no vector database, model-generated summaries or additional planning calls.
Separate the decision budget from the simulated currency.

## Inference

Start with the offline suite. The live adapters use official libraries and structured JSON.
Model outputs remain subject to the local economic rules.
The SDK tests use simulated HTTP responses. No external service validates those fixtures.

| Route | Integration decision |
|---|---|
| [OpenAI Responses](https://developers.openai.com/api/docs/guides/structured-outputs) | Use a dated model with reasoning effort set to none. Request structured decisions without tools. |
| [Anthropic Messages](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) | Request structured decisions with an explicit output limit. |
| [ChatGPT sign-in for open source](https://developers.openai.com/siwc/token-sharing-open-source) | Some accounts can share a plan allowance. The [preview limits](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) exclude the output limit needed here. |
| [Claude Agent SDK](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) | Subscription allowances can apply. Additional session and tool behaviour complicates this experiment. |

[OpenAI](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform) and [Anthropic](https://support.claude.com/en/articles/9876003-why-is-claude-api-usage-billed-separately-from-my-paid-claude-plan) bill APIs separately.
Some plans provide credits. Assume no credits in the estimates.

### Estimated cost

The table uses US dollars. Prices apply per million tokens at standard short-prompt rates.
Assume 1,500 input tokens and 250 billed output tokens per decision.
The estimates exclude cache discounts and do not include external taxes.

| Model | Input | Output | One expected run | Expected pilot | Fixed seed pilot |
|---|---:|---:|---:|---:|---:|
| Offline policies | 0 | 0 | 0 | 0 | 0 |
| [gpt-5.4-nano-2026-03-17](https://developers.openai.com/api/docs/models/gpt-5.4-nano) | 0.20 | 1.25 | 0.0643 | 3.09 | 3.20 |
| [claude-haiku-5-5](https://platform.claude.com/docs/en/about-claude/pricing) | 0.10 | 0.50 | 0.0289 | 1.39 | 1.44 |

The estimator multiplies expected turns by the agent count.
For each decision, multiply input and output token counts by their respective rates.
Add the products and divide by one million.

The fixed seed schedule contains 5,220 decisions.
Actual inputs include history and the response schema. Inspect a small run before a full pilot.

The CLI requires an explicit live budget of at most $10 per invocation.
A new invocation starts a new budget. The runner checks the input estimate before each generation.
It reserves 128 extra input tokens and the full output limit.
The provider count endpoint receives the same context. Count requests are separate from model decisions.

A provider error or unknown usage stops a live suite. A token interruption stops the affected run.
The local guard cannot guarantee an exact provider invoice. A timeout can hide billed usage.
Check current rates and provider billing controls before live work.
The runner refuses model identifiers without a matching price entry.

## Release and privacy

Publish code and aggregate synthetic benchmarks under the MIT license.
Keep raw journals and credentials outside version control. Private notes remain visible to the researcher.
Live providers receive the relevant agent's observation, private history and instructions.

Use a single SQLite file. Standard Python handles the current analytical workload.
Introduce another query engine only after measurements justify the extra dependency.
