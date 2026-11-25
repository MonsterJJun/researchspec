# Example: Does a learned soft prompt preserve a task policy?

**Synthetic example, not executed.** This example illustrates research design; it makes no novelty claim and contains no private results. The JSON counterpart is `soft-prompt.plan.json`.

## Research contract

Can a four-vector learned prefix retain a fixed binary-classification policy better than a length-matched frozen random prefix on unseen template families? Freeze the small backbone. Select a model, policy, dataset, and evaluation parser before any run. Novelty is unverified; compare work on soft prompt tuning and context compression before publication.

**C1:** the learned prefix improves policy accuracy over the random prefix and no-prefix controls at the chosen settings. Rival: model task priors or length alone account for the observed performance. No meaningful difference with adequate precision and valid measurement weakens C1. Imprecise estimates are inconclusive. Full text is a reference, not the length-matched comparator. This design cannot identify a unique mechanism or establish general transfer.

## E1 — development pilot (required)

- **Why / learning goal:** cheaply distinguish useful learning from trivial controls before opening the held-out split.
- **Design:** learned four-vector prefix, frozen random four-vector prefix, no prefix, full policy text. Same frozen model, tokenizer, split and parser. Set learning rate before starting; do not tune in this matched-setting study. Check parser against known positive/negative outputs first.
- **Data:** group templates before train/dev/test split. Evaluate on dev only. Test remains locked.
- **Metric:** paired accuracy difference against random (percentage points, higher is better); also compare no-prefix. Inspect errors. Estimate meaningful margin on dev, document rationale; pilot seed is descriptive only.
- **Cost:** 4 configurations × 1 seed = 4 trial slots (some are inference-only). Unknown GPU hours; measure evaluator overhead.
- **Interpretation:** promising difference → freeze margin, model, analysis and budget before E2; contradiction → check implementation/task priors then revise or stop; uncertainty → improve measurement on dev, defer E2.

## E2 — held-out confirmation (conditional on E1)

- **Why / learning goal:** determine whether the contrast persists on unseen templates rather than reflecting development selection.
- **Design:** same four configurations and frozen protocol; illustrative 3 independent training seeds. Three is not a power guarantee; defer if pilot variability and budget do not justify the confirmation. Evaluate once on held-out template families.
- **Metric and analysis:** held-out paired accuracy difference versus random and no-prefix, per-seed results and uncertainty respecting template groups. Set meaningful effect and interval rule before test access. Report failures; do not select a best seed.
- **Cost:** 4 configurations × 3 seeds = 12 trial slots.
- **Interpretation:** support → report bounded evidence for C1 at these settings; contradiction → report failure to confirm, revisit development hypotheses; uncertainty → report uncertainty and use fresh held-out data if redesigning.

## Budget and review

Total: 16 planned trial slots including conditional work, no tuning trials. Record model/data revisions, split IDs, command/config, seeds, per-run outputs, failed runs, training and evaluation time. No GPU-hour estimate until measured. An equal-budget tuned comparison would require a separate study.

Self-review: added random/no-prefix controls, fixed the initial LR, locked the template-family split. Confirmation margin and precision remain unresolved. **Ready to prepare the pilot**, not ready to claim a result. Next action: choose data/model and validate the evaluator. Do not start training without approval.
