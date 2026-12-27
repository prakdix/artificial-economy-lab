# Artificial Economy Laboratory

[![Verify laboratory](https://github.com/prakdix/artificial-economy-lab/actions/workflows/test.yml/badge.svg)](https://github.com/prakdix/artificial-economy-lab/actions/workflows/test.yml)
[Protocol v0.1](docs/experiments.md) · [MIT license](LICENSE)

**When do autonomous agents specialize, and who benefits from exchange?**

Three agents share a market. Each starts with 100 coins. Each earns one point for every complete set of two goods it consumes.
No agent receives a profession or a social objective.

An agent can make a complete set alone. Two agents can make four sets together if they choose complementary goods and trade successfully.
What happens when production access rotates between pairs?

This laboratory measures agent behaviour under explicit economic rules. **These experiments provide no direct evidence about human behaviour.**

## First result from the offline controls

The reference suite contains 144 runs. Replay verified all 5,220 turns.
The table gives mean collective consumption per measured turn.

| Condition | Self-sufficient | Random | Coordinated | Maximum |
|---|---:|---:|---:|---:|
| A · Equal production returns | 3 | 1.025 | 3 | 3 |
| B · Higher single-good output | 3 | 1.094 | 5 | 5 |
| C · Rotating production access | 2 | 0.622 | 4 | 4 |
| D · Rotating access and messages | 2 | 0.622 | 4 | 4 |

**Why run a random control?** Random agents consumed fewer sets in C than in B.
Their gain relative to self-sufficiency increased by 0.528 sets per turn.
The self-sufficiency benchmark fell by one full set.
This difference can arise without any adaptation.

The scripted agents send no messages. Their identical results in C and D provide a control for unintended changes in the rules.
These results cover offline policies only. No language model participated.

[Condition means](results/conditions.csv) · [Paired comparisons](results/comparisons.csv) · [Interpretation](docs/experiments.md#analysis)

## Run the laboratory

Use Python 3.14. The initial installation needs network access. Offline experiments need no credentials.

```sh
git clone https://github.com/prakdix/artificial-economy-lab.git
cd artificial-economy-lab
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
econlab validate configs/pilot.yaml
econlab run configs/pilot.yaml --provider mock
econlab benchmark --protocol v0.1
```

The benchmark runs all four conditions with three policies. It checks each run through replay.
Find the reports under `runs/benchmark/`. Each row in `runs.csv` includes a run identifier.

SQLite stores complete records in `runs/lab.sqlite`. Add `--db PATH` before the command to use another database.

### Inspect an experiment

Replace `RUN_ID` and `OTHER_ID` with identifiers from the same database.

```sh
econlab run configs/pilot.yaml --condition D --provider random --seed 7
econlab inspect RUN_ID
econlab replay RUN_ID --verify
econlab rerun RUN_ID
econlab compare RUN_ID OTHER_ID
econlab export RUN_ID --format csv
```

**Replay** reconstructs the economy from recorded decisions. It uses no inference.
**Rerun** starts a new experiment with the same configuration. A live model can return different decisions.

### Reproduce the development environment

Use a fresh virtual environment for exact dependency versions.

```sh
python -m pip install -r requirements-lock.txt
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
ruff check src tests
ruff format --check src tests
pytest -q
```

GitHub Actions also regenerates the offline results and compares them with the published files.

### Optional live inference

The adapters use the OpenAI Responses API and the Anthropic Messages API.
The automated tests use simulated HTTP responses. Live operation requires separate verification.

Install the provider libraries with `python -m pip install -e '.[providers]'`.
Set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` outside the project.
Keep API keys, private notes, databases and raw exports out of Git.

```sh
# Estimate one run without sending requests.
econlab estimate configs/pilot.yaml --provider openai

# These commands can incur charges. Each has a separate spending limit.
econlab run configs/pilot.yaml --provider openai --budget-usd 1
econlab pilot --provider anthropic --budget-usd 10
```

The pilot runs all conditions for one provider. The local spending check uses estimated standard rates.
See [costs and limitations](docs/decisions.md#inference) before you enable live calls.

## Research documentation

| Topic | Guide |
|---|---|
| Evidence and research limits | [Research](docs/research.md) |
| Experimental conditions and measurements | [Protocol](docs/experiments.md) |
| Data flow, actions and storage | [Architecture](docs/architecture.md) |
| Design choices and cost estimates | [Decisions](docs/decisions.md) |
| Development milestones | [Roadmap](docs/roadmap.md) |
