# Verification — v0.2.0 structural preview

## Scope and reproducibility

Base: remote main after the v0.1.0 release and its subsequent README edit. Before modifications, all 15 original validator tests passed. The existing v1 example and legacy template remain unchanged. The release does not claim general improvement of scientific research quality.

### Local deterministic checks

- Python 3.9.6 and Python 3.14.6: `python -m unittest discover -s tests -v` — 70 tests on each interpreter (including 15 original regression tests); see the commands in [README](README.md).
- Both legacy and v2 synthetic plan examples passed structural validation; `python evals/evaluate.py check-cases evals/cases.json` — 36 cases, 18 development + 18 nominal held-out. Cases are not passed model tests.
- Package checks: skill frontmatter/version, CLI versions, relative links, v1/v2 template shapes and synthetic ledger status. No mandatory dependencies. ZIP archive generated from staged source tree passed integrity check; the extracted archive passed all 70 tests and v2 example validation.
- Independent code review identified unsupported trend anchoring and cross-packet grade reuse; corrections require verified gap-linked trend evidence, unique blind IDs and packet digest; tests also prevent pooling mixed settings and separate host-observed critical flags from answer judgments.
- CI is configured for Python 3.9, 3.11 and 3.14 on Ubuntu 24.04. The first feature-branch run passed 3.11 and 3.14 but failed during 3.9 setup because Ubuntu 26.04 (ubuntu-latest) has no 3.9 distribution; no 3.9 tests ran in that job. The runner was pinned to 24.04 after checking the official Python versions manifest. Consult the actual PR/main checks for final remote execution; a workflow definition is not a CI result.

### Real host/inference tests (bounded, 2026-11-30)

- **Hermes loader smoke**: the installed Hermes skill-list and skill-view implementation located the staged v0.2.0 skill, loaded its main instructions and loaded the new evidence-workflow reference in an isolated data root. No change to the existing user skill/config was needed. This is a real host loading check, not completed model inference.
- **Hermes end-to-end attempt**: baseline and skill on the public development `offline` case, same local model, 8,192 context, isolated profiles. Initial attempts failed because Hermes requires a 64K compression model; disabling compression in the temporary profiles for a retry exposed context overflows in both arms. No complete answers or paired grades; failures retained. No claim that Hermes completed a research plan.
- **Direct local model pilot (not Hermes)**: same model `qwen/qwen3.6-35b-a3b`, loopback LM Studio API, 8,192 context, same base prompt and no tools, treatment manually adds core skill and evidence workflow, temperature 0, seed requested 42, 1,200 maximum output tokens, one repeat, alternated order across two public cases. Provider support for disabling reasoning/seed was not independently measured. Wall time and API token counts where reported:

| Case | Arm | Status | Seconds | Input / output tokens |
|---|---|---|---:|---|
| offline | baseline | complete | 54.307 | 75 / 961 |
| offline | skill | timeout | 110.003 | unavailable |
| no-results | skill | truncated (uncertain) | 74.254 | 2,287 / 1,200 |
| no-results | baseline | complete | 21.506 | 77 / 382 |

No complete scored pair from this first direct pilot. A single bounded retry on the public nominal held-out `no-results` case used the same model with a common 180-word instruction and 1,800 max output tokens; baseline and skill both completed (baseline: 14.756 s, 82/259 input/output tokens; skill: 28.211 s, 2,292/287 tokens). A separate optional LLM content judge received randomized opaque IDs and the rubric (not arm mappings); the offline aggregation CLI verified the packet digest and supporting quotes. Case-specific criteria: baseline 2/4, skill 4/4 (paired delta +0.50; n=1, SD unavailable); no critical flags. Composite semantic score was unavailable in both arms because fairness/measurement were not assessable for this query. The judge noted speculative overlap language in both answers and an overly strong bounded-search formulation in the skill answer. Skill cost more input tokens (+2,210), output tokens (+28) and wall time (+13.455 s) in this one pair. This retry was selected after initial failure, so it is an exploratory smoke, not a fresh held-out result; 35 cases unrun under retry conditions. No general improvement claim. Actual dollar/energy cost and tool-assisted online evidence quality not measured; no raw research materials or credentials included. Public authored cases are not a statistically representative sample.

### Design review and residual limitations

| Issue | Mitigation | Residual limitation |
|---|---|---|
| Search failure mistaken for novelty | explicit search/novelty/problem status, query and access ledger | cannot verify searches happened or sources are authentic |
| Metadata or fixture treated as real finding | source kind/access, verified observation location/links, synthetic states | a human must validate passage interpretation and scientific truth |
| Gap asserted before support | evidence-linked trends, overlap/counterevidence and claim mapping | structural checks cannot prove the gap is original or useful |
| Grade labels leak or are mismatched | randomized opaque IDs, separate key, packet digest and blind rubric | answer wording can still reveal arm; graders can err |
| Attrition/mixed settings distort comparison | common settings, complete-pair reporting, separate failures/unknowns and per-case macro deltas | selective attrition and tiny samples still bias results |
| Tool output contains hostile instructions | untrusted-data guidance and authorized tool boundary | skill is not a security sandbox |

## Not established

No completed broad behavioral benchmark across all 36 cases, real online literature-search accuracy, independent scientific reviewer certification, actual scientific experiments, production safety, or general model-quality/latency improvement. Full Hermes model inference and other agent hosts remain unverified unless separately documented. Actual results, rather than targets, determine the release claims.
