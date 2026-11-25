# Research design patterns

These are original operational recommendations derived from public research guidance, not internal lab protocols or endorsements.

## Pick the design by the claim

| Claim | Minimal discriminative design | Typical rival | What it cannot establish |
|---|---|---|---|
| A method improves a task | Matched baseline + proposed method; equal validation tuning budget; paired held-out evaluation | Tuning or compute advantage | Mechanism or broad generalization |
| A component matters | Full method vs removing/replacing component; factorial design if interactions are claimed | Parameter count, compute, or regularization changes | Necessity in every setting |
| A latent representation controls behavior | Intervention on the candidate feature plus random, matched-norm, and no-intervention controls; measure downstream behavior | General perturbation or distribution shift | A unique causal mechanism without stronger controls |
| A method reduces cost | Compare at matched quality, or report quality–cost Pareto frontier; record prefill, decode, peak memory | Different hardware, cache, batch or sequence lengths | Universal speedup |
| A defense improves safety | Authorized controlled evaluation with benign and disallowed cases, fixed threat model, held-out attack families, utility/false-positive metrics | Blanket refusal or evaluator leakage | Protection from unknown adaptive attacks |
| A result transfers | Pre-specified different model/data/domain not used in tuning | Shared templates, contamination | Transfer to all future settings |

## Sequence by uncertainty, not by checklist

1. **Sanity**: verify that the metric reacts to a known positive and negative control; check data alignment, masking, implementation and split isolation.
2. **Pilot**: use reduced models/data/steps when the mechanism still exists at that scale. Define what would justify proceeding. Small-scale failure may reflect scale mismatch; document it.
3. **Controlled comparison**: isolate the scientific variable and match fixed settings, using paired seeds/data where suitable. If optimizing performance, tune nuisance variables fairly on validation data with comparable budget, record all trials.
4. **Mechanism**: probe candidate explanations, use interventions and matched controls. A PCA visualization can suggest a hypothesis but cannot alone establish function or causality. Gradient cosine and norms characterize optimization geometry, not automatically semantic independence.
5. **Confirmation**: freeze method, thresholds and analysis after exploration. Use held-out data and independent replicates where feasible. Treat post-hoc analyses as exploratory and label them.

## Measurement and cost

- Identify independent units (training seeds, users, documents, datasets, etc.). For paired item-level outcomes, resample appropriate groups or use a paired test when assumptions fit. Do not count correlated tokens as independent observations.
- Predefine primary metrics and minimum relevant effects; report uncertainty and secondary safety/quality metrics. For small pilots, estimate variance and use it to plan confirmation; do not infer a universal seed count.
- Test cost can dominate training cost. Count trials, seeds, evaluation sets, baselines, search costs and compute separately. Unknown runtime stays unknown until measured. Record hardware, software/commit, data hashes/splits, seed, config, checkpoints, per-run metrics, failed runs and exact commands.
- A result close to a threshold with wide uncertainty is inconclusive, not equivalent. Avoid p-hacking, best-seed reporting and claims of equivalence without a suitable margin/design.

## Local research tools

If authorized and available, use local notes via RAG/TracePack to recover actual conditions and source lines. Verify relevant passages, retain document/version references, and separate local observations from published claims. Do not treat missing retrieval as proof that no work exists. External searches must not disclose private experiment details without permission.

## Source mapping

- Google Research, *Deep Learning Tuning Playbook*: scientific/nuisance/fixed factors, informative and affordable studies, iteration. https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook/scientific
- Anthropic, *Toy Models of Superposition*: controlled small-model setting to study a representation phenomenon. https://www.anthropic.com/research/toy-models-of-superposition
- Anthropic, *Automated Weak-to-Strong Researcher*: small-model experimental loop and evaluation design. https://alignment.anthropic.com/2026/automated-w2s-researcher/
- OpenAI, *Spinning Up as a Deep RL Researcher*: simple debugging environments, prior work, strong baselines, claim-level ablations. https://spinningup.openai.com/en/latest/spinningup/spinningup.html
- Pineau et al., *Improving Reproducibility in Machine Learning Research*, JMLR 2021: reproducibility program and checklist. https://www.jmlr.org/papers/v22/20-303.html

The decision graph, conditional experiment cards and local tool boundaries are ResearchSpec design choices. Sources are not evidence that every researcher at these organizations uses this exact process.
