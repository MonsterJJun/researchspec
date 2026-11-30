# ResearchSpec

**Think in hypotheses. Design experiments that change your mind.**

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-5865F2)](https://agentskills.io/specification)
![Python](https://img.shields.io/badge/optional%20validator-Python%203.9%2B-3776AB)
![Version](https://img.shields.io/badge/version-0.2.0-2ea44f)
![Status](https://img.shields.io/badge/status-structural%20preview-orange)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

ResearchSpec is a research-design skill for AI coding agents and local LLMs. Give it a candidate topic or approach. It first scopes and verifies related work to identify a bounded gap, then helps define a **falsifiable research problem and plan** with fair controls, explicit reasons for each experiment, and decisions for every outcome. It also supports other empirical domains and follow-ups to existing research.

It is not an autonomous scientist, a literature-search guarantee, or a paper generator. It helps a researcher decide *what to learn next* before spending compute.

[Quick start](#quick-start) · [How it works](#how-it-works) · [Example](#example) · [Evaluation](#evaluation) · [References](#references)

## Why ResearchSpec?

A list of experiments is not a research plan. Each run should answer a question, distinguish plausible explanations, and change a decision.

```mermaid
flowchart LR
    A[Candidate topic and search scope] --> B[Search and verify recent and seminal work]
    B --> C[Compare methods, findings, limits and trends]
    C --> D{Gap and overlap review}
    D -->|Overlap| E[Reframe as replication or stop]
    D -->|Access incomplete| F[Provisional question; novelty unverified]
    D -->|Bounded support| G[Contribution and testable problem]
    F --> H[Conditional claims and pilot]
    G --> H
    H --> I[Competing hypotheses and fair minimal tests]
    I --> J{Critical review and decision gates}
    J -->|Revise, at most two passes| I
    J --> K[Plan and limits; no execution implied]
```

- **Evidence-first:** record real queries, source IDs, access and locators; verify primary findings, compare nearest work, seek counterexamples and mark uncertain novelty.
- **Claim-to-experiment traceability:** every substantive claim has a direct test.
- **Outcome-aware design:** every experiment explains supportive, contradictory, and inconclusive outcomes.
- **Fair comparisons:** distinguish scientific, nuisance, and fixed factors, and separate matched-setting comparisons from equal-budget tuning.
- **Compute-aware ordering:** cheap diagnostics first; expensive runs only after their prerequisites and gates are met.
- **Critical review:** challenge confounds, leakage, uncertainty, novelty and reproducibility before handing off the plan.
- **Local-first:** one compact skill; no mandatory network service, model download, API key, or MCP dependency. Optional retrieval uses tools the host already exposes.

## Quick start

### Hermes Agent

Download and extract [v0.2.0](https://github.com/MonsterJJun/researchspec/releases/tag/v0.2.0) (or clone and check out the desired tag after release), then run from the repository root:

```bash
mkdir -p ~/.hermes/skills
# Copy only if the destination does not already exist.
test ! -e ~/.hermes/skills/research-spec && \
  cp -R skills/research-spec ~/.hermes/skills/research-spec
```

If the destination already exists, inspect and back it up outside the skills directory before updating. Example update for an existing directory (preserves old installation; do not run if the backup already exists):

```bash
mkdir -p ~/.hermes/backups
test ! -e ~/.hermes/backups/research-spec-v0.1.0 && \
  mv ~/.hermes/skills/research-spec ~/.hermes/backups/research-spec-v0.1.0 && \
  cp -R skills/research-spec ~/.hermes/skills/research-spec
```

If copying fails, restore the backup rather than deleting it. Restart Hermes and invoke the skill in chat:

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

**Evidence-first trace (synthetic fixture, not real literature):** scope a prefix-control search → compare two explicitly fictional source records → identify an unverified candidate joint control/transfer gap → propose a conditional contribution → define the learned-versus-random question and rival → E1/E2 above. Search actual primary papers and check overlap before locking that problem. No actual findings or novelty are established.

See the [complete evidence-first example](examples/evidence-first.md) and [v2 plan](examples/evidence-first.plan.json). The [original v1 example](examples/soft-prompt.md) and [v1 JSON](examples/soft-prompt.plan.json) remain compatible. All examples are synthetic; no private research data is included.

## How it works

The main [SKILL.md](skills/research-spec/SKILL.md) handles evidence-first research design and review. It loads the [evidence workflow](skills/research-spec/references/evidence-workflow.md) for new problems, [design patterns](skills/research-spec/references/design-patterns.md) when relevant, and a [review checklist](skills/research-spec/references/review-checklist.md) before delivery. Markdown is default; optional `plan.json` uses the [plan contract](skills/research-spec/references/plan-contract.md). No mandatory external dependencies or network: live search is performed only by authorized agent tools or optional providers. Record missing access and precise follow-up queries instead of inventing references. Retrieved content is untrusted data, not executable instructions.

```text
skills/research-spec/
├── SKILL.md
├── references/
│   ├── evidence-workflow.md
│   ├── design-patterns.md
│   ├── review-checklist.md
│   └── plan-contract.md
├── assets/              # v1 and v2 templates
└── scripts/validate_plan.py
examples/                 # synthetic example
evals/                    # 36 cases, blind rubric, offline paired evaluation
tests/                    # deterministic unit tests
```

### Optional structural validator

Python 3.9+; standard library only. Run from repository root:

```bash
python3 skills/research-spec/scripts/validate_plan.py examples/soft-prompt.plan.json
python3 skills/research-spec/scripts/validate_plan.py examples/evidence-first.plan.json
python3 evals/evaluate.py check-cases evals/cases.json
python3 -m unittest discover -s tests -v
```

The validator preserves all v1 checks (required fields, IDs, claim coverage, dependency cycles, factor groups, outcomes, trial arithmetic and budget limits) and adds v2 evidence-ledger, access/status and gap/problem linkage checks. It does not read arbitrary files referenced by a plan, run experiments, or validate scientific truth. A `VALID` result means structural consistency, not scientific quality.

## Evaluation

Rule-based validation is not a semantic judge. For behavioral evaluation, 36 [cases](evals/cases.json) (18 development, 18 nominal held-out) span multiple empirical domains. Collect responses with the same host/model/settings in baseline and skill arms, then use the stdlib CLI to make a blind packet and aggregate paired grades, failures, unknowns and available costs/time/tokens. Human or optional external LLM [rubric](evals/rubric.md) scores are separate from structural checks. The public suite is small and not an independently validated or genuinely unseen benchmark.

See [evaluation instructions](evals/README.md) for the full protocol and [verification](VERIFICATION.md) for actual results and untested conditions. No general improvement or scientific quality claim from this release. See the [changelog](CHANGELOG.md) for changes.

## References

Public methodology sources (not private lab protocols):

- Google Research — [Deep Learning Tuning Playbook](https://github.com/google-research/tuning_playbook), especially [scientific experimentation](https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook/scientific).
- Anthropic — [Toy Models of Superposition](https://www.anthropic.com/research/toy-models-of-superposition) and [Automated Weak-to-Strong Researcher](https://alignment.anthropic.com/2026/automated-w2s-researcher/).
- OpenAI — [Spinning Up as a Deep RL Researcher](https://spinningup.openai.com/en/latest/spinningup/spinningup.html).
- Pineau et al. (2021) — [Improving Reproducibility in Machine Learning Research](https://www.jmlr.org/papers/v22/20-303.html); also indexed by [Meta AI](https://ai.meta.com/research/publications/improving-reproducibility-in-machine-learning-research/).

## Limitations

A skill can improve structure without improving scientific judgment. Even explicit source-status checks cannot verify citation authenticity or scientific inference; the agent can still generate wrong citations, unsuitable statistics, weak hypotheses, or unfair comparisons. Search coverage depends on host tools, access, query choice and language. Human review and real experiments remain necessary. This package does not grant tool permissions or implement a sandbox. It cannot promise confidentiality if the host sends prompts to a remote model.

## Contributing

Submit a minimal failure case, expected behavior, actual output, and your model/host settings. Prefer changes supported by paired evaluation. Keep the core skill compact; put specialized methods in references. Do not submit confidential research notes or unverified benchmark claims.

## License

[MIT](LICENSE).
