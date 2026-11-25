# ResearchSpec

**Think in hypotheses. Design experiments that change your mind.**

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-5865F2)](https://agentskills.io/specification)
![Python](https://img.shields.io/badge/optional%20validator-Python%203.9%2B-3776AB)
![Status](https://img.shields.io/badge/status-preview-orange)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

ResearchSpec is a research-design skill for AI coding agents and local LLMs. Give it a research problem and your proposed approach. Get a **falsifiable research plan** with controlled experiments, explicit reasons for running each one, and decisions for every possible outcome.

It is not an autonomous scientist, a literature-search guarantee, or a paper generator. It helps a researcher decide *what to learn next* before spending compute.

[Quick start](#quick-start) · [How it works](#how-it-works) · [Example](#example) · [Evaluation](#evaluation) · [References](#references)

## Why ResearchSpec?

A list of experiments is not a research plan. Each run should answer a question, distinguish plausible explanations, and change a decision.

```mermaid
flowchart LR
    A[Research idea] --> B[Claims and rival hypotheses]
    B --> C[Minimal discriminative pilot]
    C --> D{Evidence and decision gate}
    D -->|Support| E[Controlled or held-out study]
    D -->|Contradict| F[Revise or stop]
    D -->|Uncertain| G[Improve measurement]
    F --> B
    G --> C
    E --> H[Evidence-bounded conclusions]
```

- **Claim-to-experiment traceability:** every substantive claim has a direct test.
- **Outcome-aware design:** every experiment explains supportive, contradictory, and inconclusive outcomes.
- **Fair comparisons:** distinguish scientific, nuisance, and fixed factors, and separate matched-setting comparisons from equal-budget tuning.
- **Compute-aware ordering:** cheap diagnostics first; expensive runs only after their prerequisites and gates are met.
- **Critical review:** challenge confounds, leakage, uncertainty, novelty and reproducibility before handing off the plan.
- **Local-first:** one compact skill; no mandatory network service, model download, API key, or MCP dependency. Optional retrieval uses tools the host already exposes.

## Quick start

### Hermes Agent

Download and extract this repository's archive, then run from the repository root:

```bash
mkdir -p ~/.hermes/skills
# Copy only if the destination does not already exist.
test ! -e ~/.hermes/skills/research-spec && \
  cp -R skills/research-spec ~/.hermes/skills/research-spec
```

If the destination already exists, inspect and back it up before updating it. Restart Hermes and invoke the skill in chat:

```text
/research-spec I want to use a learned soft prefix to retain a task policy. I have one GPU. Design the smallest experiments that would validate or falsify my idea.
```

Natural-language activation may also work depending on the host. See the [Hermes skills documentation](https://hermes-agent.nousresearch.com/docs/guides/work-with-skills).

### Other Agent Skills hosts

Copy the entire `skills/research-spec/` directory into your host's supported skills directory, preserving `references/`, `scripts/` and `assets/`. Invoke `research-spec` using the host's skill mechanism. The package follows the [Agent Skills format](https://agentskills.io/specification); individual hosts have not been integration-tested in this release.

### With an existing local RAG / MCP

No configuration changes are required. If your host exposes a local note-search or evidence tool, the skill can use it when authorized and relevant. It does not require a particular MCP tool name or send private notes to a remote service itself. Your agent's existing provider and tool permissions still determine where data goes.

## Example

**Input**

> I want to train a short soft prompt to preserve a classification policy. Does it actually learn useful information, or is the model relying on task priors?

**Illustrative output excerpt (not a measured result)**

| Experiment | Why run it? | Decision |
|---|---|---|
| E1 — development pilot | Contrast a learned prefix with random and no-prefix controls. Include full text as a reference. | Continue only if the evaluator is sound and a meaningful difference is plausible. |
| E2 — held-out confirmation | Check whether the difference survives unseen template families. | Report bounded evidence, failure to confirm, or uncertainty. |

Each full experiment card contains the claim, hypothesis and rival, intervention, comparator, data, metrics and units, uncertainty, confounds, artifacts, run budget and decision gate.

See the [complete example](examples/soft-prompt.md) and its [machine-readable plan](examples/soft-prompt.plan.json). Both are synthetic; no private research data is included.

## How it works

The main [SKILL.md](skills/research-spec/SKILL.md) handles intent, experiment design and review. It loads [design patterns](skills/research-spec/references/design-patterns.md) and a [review checklist](skills/research-spec/references/review-checklist.md) when needed. The default output is Markdown. For automation, opt into `plan.json` using the [plan contract](skills/research-spec/references/plan-contract.md).

```text
skills/research-spec/
├── SKILL.md
├── references/
│   ├── design-patterns.md
│   ├── review-checklist.md
│   └── plan-contract.md
├── assets/plan-template.json
└── scripts/validate_plan.py
examples/                 # synthetic example
evals/                    # behavioral evaluation cases and protocol
tests/                    # deterministic unit tests
```

### Optional structural validator

Python 3.9+; standard library only. Run from repository root:

```bash
python3 skills/research-spec/scripts/validate_plan.py examples/soft-prompt.plan.json
python3 -m unittest discover -s tests -v
```

The validator checks required fields, IDs, claim coverage, dependency cycles, factor-group overlap, outcome fields, trial arithmetic and budget limits. It does not read arbitrary files referenced by a plan, run experiments, or validate scientific truth. A `VALID` result means structural consistency, not scientific quality.

## Evaluation

| Check | v0.1.0 preview |
|---|---|
| Structural validator tests | Passed locally (see [verification](VERIFICATION.md)) |
| Synthetic JSON example | Validated locally |
| Agent-level baseline vs skill | Not run |
| Hermes / LM Studio integration | Not run |
| Research quality or latency improvement | Not established |

Six [behavioral cases](evals/cases.json) and an [evaluation protocol](evals/README.md) are provided to compare answers with and without the skill using the same model and tools. Score falsifiability, fair controls, decision value, uncertainty, feasibility and critical failures. Record token usage and latency rather than assuming that a longer plan is better.

## Related projects

| Project | Focus | ResearchSpec's narrower scope |
|---|---|---|
| [REA](https://github.com/morluto/rea) | Evidence-driven reverse engineering via MCP/CLI | Research-methodology guidance, not reverse engineering |
| [Superpowers](https://github.com/obra/superpowers) | Structured software-engineering skills and review | Claim-driven scientific experiment planning |
| [Matt Pocock Skills](https://github.com/mattpocock/skills) | Engineering specs, interviews and research workflows | Experiment rationale and outcome decisions |
| [Anthropic Skills](https://github.com/anthropics/skills) | Skill authoring and iterative evaluation | A domain-specific research planning skill |
| [autoresearch](https://github.com/karpathy/autoresearch) | Autonomous bounded training experiments | Human-approved design before execution |
| [AI Scientist](https://github.com/SakanaAI/AI-Scientist) | Automated discovery, experimentation and writing | A small, portable, planning-only component |

These are inspirations and related systems, not dependencies or evidence of novelty. ResearchSpec is an independent project, not affiliated with any of these authors or organizations.

## References

Public methodology sources (not private lab protocols):

- Google Research — [Deep Learning Tuning Playbook](https://github.com/google-research/tuning_playbook), especially [scientific experimentation](https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook/scientific).
- Anthropic — [Toy Models of Superposition](https://www.anthropic.com/research/toy-models-of-superposition) and [Automated Weak-to-Strong Researcher](https://alignment.anthropic.com/2026/automated-w2s-researcher/).
- OpenAI — [Spinning Up as a Deep RL Researcher](https://spinningup.openai.com/en/latest/spinningup/spinningup.html).
- Pineau et al. (2021) — [Improving Reproducibility in Machine Learning Research](https://www.jmlr.org/papers/v22/20-303.html); also indexed by [Meta AI](https://ai.meta.com/research/publications/improving-reproducibility-in-machine-learning-research/).

## Limitations

A skill can improve structure without improving scientific judgment. It can still generate wrong citations, unsuitable statistics, weak hypotheses, or unfair comparisons. Human review and real experiments remain necessary. This package does not grant tool permissions or implement a sandbox. It cannot promise confidentiality if the host sends prompts to a remote model.

## Contributing

Submit a minimal failure case, expected behavior, actual output, and your model/host settings. Prefer changes supported by paired evaluation. Keep the core skill compact; put specialized methods in references. Do not submit confidential research notes or unverified benchmark claims.

## License

[MIT](LICENSE).
