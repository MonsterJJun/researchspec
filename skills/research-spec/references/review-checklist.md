# Final review: try to break the plan

Before delivering, challenge the proposed study. A reviewer can be the same agent in a separate review pass; call it a self-review unless another reviewer actually ran.

| Check | Reject or revise when |
|---|---|
| Research question | A vague improvement has no measurable contrast or target population. |
| Evidence | Query/date/scope or inclusion/exclusion missing; citations do not support the claim, unavailable sources are called verified, or absence of retrieved work is treated as novelty. |
| Gap and contribution | Problem was locked before related work, recent/seminal or nearest comparator not checked, evidence and inference conflated, counterevidence/overlap ignored, synthetic or metadata-only records treated as scientific findings. |
| Falsifiability | No result would change the researcher's mind. |
| Identifiability | Multiple variables change without a design separating their effects. |
| Fairness | Proposed method gets more tuning, tokens, examples or compute without disclosure. |
| Measurement | Metric is misaligned, evaluator is unvalidated, or false positives/utility are ignored for defenses. |
| Leakage | Test data affects training, thresholds, retrieval, or hyperparameter selection. |
| Uncertainty | Best seed is reported as typical, independent units are confused, or the threshold has no rationale. |
| Mechanism | Correlation, probes, visualization or attention are interpreted as causal proof without controls. |
| Decision value | A run has no question, no discriminative predictions, or no consequence if it fails. |
| Feasibility | Unknown runtime becomes invented GPU hours, or budget omits tuning and repeats. |
| Reproducibility | Code/data versions, configurations, metrics or failed runs cannot be recovered. |
| Ethics/scope | Unapproved execution, disclosure, or testing on third-party systems is implied. |

Record: issue → correction → remaining limitation. Give a recommendation: ready for pilot / needs redesign / blocked. Structural validation checks consistency only; it cannot determine novelty, statistical power, factual accuracy or the validity of a scientific inference.

Limit targeted refinements to two passes; preserve unresolved issues. Human or optional LLM semantic review is distinct from automated structural checks; state who reviewed, which rubric/evidence, and uncertainty. Never claim an independent reviewer was run unless it actually was.
