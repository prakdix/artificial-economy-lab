# Research basis

## What can this laboratory establish?

The first study asks whether agents with identical abilities adopt persistent production roles.
It also tests how rotating access and messages affect economic outcomes.

A language model generates decisions from its training and current context.
We cannot infer human preferences, intelligence or future labour markets from these decisions.
A result applies to the specified model, prompt, observation history and rules.

## Evidence behind the design

| Work | Relevant finding or method | Design consequence |
|---|---|---|
| [Gode and Sunder, 1993](https://www.journals.uchicago.edu/doi/10.1086/261868) | Constrained random traders achieved high efficiency in their auction experiments. | Run random policies through the same engine. |
| [Crockett, Smith and Wilson, 2009](https://academic.oup.com/ej/article-abstract/119/539/1162/5089577) | Participants developed patterns of exchange and specialization under controlled rules. | Distinguish available gains from realized consumption. |
| [ABCE, 2013](https://www.jasss.org/16/3/1.html) | Researchers separated individual decisions from the implementation of exchanges and production. | Keep model access outside the economic engine. |
| [Grimm et al., 2020](https://jasss.soc.surrey.ac.uk/23/2/7.html) | The authors describe a standard format for documenting agent-based models. | Record scheduling, inputs, state transitions and observations. |
| [The AI Economist, 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9067926/) | Agents developed specialized roles when production skills differed. | Hold productive abilities equal during the pilot. |
| [Emergent Bartering Behaviour, 2022](https://arxiv.org/abs/2205.06760) | Researchers varied preferences, spatial resources and exchange rules. | Treat the economic environment as an experimental intervention. |
| [Generative Agents, 2023](https://arxiv.org/abs/2304.03442) | The authors combined memory, planning and reflection to produce social interactions. | Keep the first memory mechanism simple and visible. |
| [EconAgent, 2024](https://aclanthology.org/2024.acl-long.829/) | Researchers studied macroeconomic decisions through language models. | Inspect individual decisions alongside aggregate distributions. |
| [GovSim, 2024](https://papers.nips.cc/paper_files/paper/2024/hash/ca9567d8ef6b2ea2da0d7eed57b933ee-Abstract-Conference.html) | Communication influenced collective resource use in social dilemmas. | Compare otherwise identical conditions with and without public messages. |
| [Project Sid, preprint](https://arxiv.org/html/2411.00114v1) | Researchers reported role formation with shared goals and social awareness. | Measure executed choices and omit professional roles from instructions. |
| [CoffeeBench, preprint](https://arxiv.org/abs/2606.16613) | Researchers evaluated agents in a supply chain with assigned business roles. | Separate role formation from performance in assigned roles. |

Existing studies already investigate specialization, trading and economic institutions.
This project makes no priority claim. Its contribution depends on the quality of the controls and the reproducibility of future evidence.

## Threats to validity

- **Prompt sensitivity.** Minor wording changes can affect collective outcomes. Preserve the exact prompts and vary wording in a later replication. See [Sense and Sensitivity](https://arxiv.org/abs/2412.05093).
- **Predetermined outcomes.** Objectives and constraints can induce apparently spontaneous behaviour. See the [PIMMUR preprint](https://arxiv.org/abs/2509.18052).
- **Small populations.** One agent can dominate aggregate outcomes. Treat a complete independent run as one observation.
- **Shared training.** Different agents can reproduce the same learned convention. Test other models and labels before generalizing.
- **Resource access.** Rotating participation changes the number of producers and their partners. This prevents a general causal claim about scarcity.
- **Cooperation.** A mutually profitable trade cannot distinguish self-interest from concern for others.
- **Money.** Cash has no terminal reward. A seller can give up unusable surplus at no cost. Sales alone cannot establish a preference for money.
- **Computation.** Model identity changes many capabilities at once. Vary inference budgets independently before interpreting performance differences.

## Ending a run

[Fréchette and Yuksel](https://gfrechette.com/print/Frechette_2017a.pdf) compared several ways to implement repeated interaction.
[Kang's preprint](https://arxiv.org/pdf/2603.18563#page=36) describes a guaranteed period followed by random termination.
Its protocol treats the continuation probability as common knowledge.
The [prompt templates](https://arxiv.org/pdf/2603.18563#page=93) leave a placeholder for the rules.
We cannot verify the exact stopping instruction from those templates.

[Bichler et al., Section 7](https://arxiv.org/html/2612.15329v1) report a late price cut in 78 of 80 runs.
When agents knew their competitor used the same model, the high price persisted in 57 of 60 runs.
Both comparisons used Gemini 3 Flash with chronological price history.
The study concerns pricing in a different market. It motivates a control for information about other agents.

[McCabe, 1989](https://doi.org/10.1016/0167-2681(89)90056-5) studied money that lost all value after a known deadline.
The returning group initially traded in much the same way.
[Experiments 3a and 3b](https://bpb-us-w2.wpmucdn.com/sites.uwm.edu/dist/8/268/files/2019/01/McCabe-1989-JEBO-22zfjug.pdf#page=8) show a later decline with extensive experience.
These results motivate a separate monetary study. They do not predict language model behaviour.

## Longer-term limits

Physical goods expire and require rival inputs. One agent's use of an input excludes another agent.
The current economy cannot test the effects of nearly free copying of intellectual work.
A later experiment needs distinct costs for creating and reproducing information goods.
Comparisons of institutions also require explicit rules for ownership and allocation.
