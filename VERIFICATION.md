# Verification — v0.1.0 preview

## Executed locally

- Python 3.13.5: `python -m unittest discover -s tests -v` — 15 tests passed.
- `python skills/research-spec/scripts/validate_plan.py examples/soft-prompt.plan.json` — valid structure.
- Package inspection: required frontmatter and directory name, relative Markdown links, JSON files, source references, ZIP integrity; no private Vault paths, credentials or local experiment results included.

## Design self-review

| Issue identified | Correction | Residual limitation |
|---|---|---|
| Large research plan can waste local context and compute | Compact core skill, optional references, pilot-first and conditional expansion | Actual token use and latency unmeasured |
| Treating fixed LR as a fair optimized comparison | Explicitly separate matched-setting tests from equal-budget nuisance tuning | Sample only addresses matched-setting claim |
| Calibration runs and evaluation time can exceed budget | Example predeclares LR, accounts for all 16 planned trial slots, notes unknown runtime and evaluator cost | Confirmation precision and actual time remain unknown |
| A favorable result alone cannot justify a mechanism claim | Competing explanations, length-matched random/no-prefix controls, claim-specific evidence | Scientific correctness still needs expert review |
| Development selection can bias final conclusions | Locked template-family test split and frozen effect criteria | Actual split and criterion not yet defined for the synthetic example |
| Structural validity can be mistaken for scientific validation | Explicit distinction in skill, CLI, README and evaluation protocol | LLM can still produce flawed plans |

## Not executed

No Hermes, LM Studio or other model-level integration; no live generation benchmark, external independent reviewer, real training run or statistical validation. Python 3.9+ is the intended compatibility target, not a tested version matrix. GitHub Actions configuration is supplied but has not run remotely. The six behavioral prompts are an evaluation suite, not passed tests. This is a structurally tested preview, not a validated claim of better scientific judgment.
