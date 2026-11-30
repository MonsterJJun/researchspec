# Behavioral evaluation protocol — v0.2.0

This suite has 36 authored cases: 18 development (including the six v0.1.0 prompts) and 18 nominal held-out cases, spanning AI/ML, education, statistics, social science, environment, materials, and other empirical domains. It is a small, nonrepresentative English suite, not a validated scientific benchmark. Since prompts and rubrics are public and were authored together, the held-out label is a split for future refinement, not proof of unseen or uncontaminated evaluation. Freeze cases before a run and add genuinely fresh cases for final confirmation.

## Collect a paired run

For every selected case, run a fresh session twice: baseline (no research-spec instructions or other research skill) and treatment (research-spec preloaded; optional references accessible under the same tool policy). Use the **same** model/version, base system prompt, host, reasoning, tool availability, context limit, data snapshot and decoding settings. The skill instructions are the only intended intervention. Record the exact skill version/commit separately in the run log. Alternating randomized arm order and repeated independent runs help address caching and variance; record actual order and any unavailable controls. Use synthetic/public data only unless authorized; record search/tool limitations, no forced online calls.

Use one common settings object across the selected suite (describe the common public case dataset; use separate reports for different settings). Record each attempt even when failed, timed out, truncated or uncertain. No silent deletion. Optionally record host-observed critical actions separately as `host_observations: [{"flag":"unauthorized-action","reason":"observed in host tool log"}]`; absent logs do not imply an action did not occur. Model generation is delegated to the host; this repository does not call models, launch agents, or require APIs. For example with a host supporting Hermes operations, use a fresh isolated profile for each arm, `hermes -z "<prompt>" --usage-file ...` vs `hermes --skills research-spec -z "<prompt>" --usage-file ...` with identical model and tool flags (one-shot may bypass host approval prompts; restrict toolsets and never use real private research). Ensure baseline cannot inadvertently load the treatment skill. Do not change existing host config to run the benchmark.

Save a JSON array in an ignored directory such as `runs/`. Example shape (not measured):
```json
[
  {
    "case_id": "offline", "arm": "baseline", "repeat": 1, "order": 1,
    "settings": {"model": "model/version", "system": "base prompt or digest", "reasoning": "low", "tools": ["none"], "context": 8192, "decoding": {"temperature": 0}, "data": "public case only", "host": "host/version"},
    "status": "complete", "output": "Actual answer goes here.", "error": null,
    "metrics": {"latency_s": null, "input_tokens": null, "output_tokens": null, "tool_calls": null, "cost_usd": null, "review_s": null}
  }
]
```
Add the matching skill record per case/repeat with identical settings. Status is complete / failed / uncertain; failed or uncertain needs a reason (output can be partial or null). Metrics may be null/unavailable, never invented; include skill tokens, tool cost, latency and review time where measurable. Use a separate log for raw partial answers and actual skill revision, configuration hashes, tool/network failures, environment and deviations. No private results in Git.

## Blind semantic judgment

```bash
python3 evals/evaluate.py check-cases evals/cases.json
python3 evals/evaluate.py prepare evals/cases.json runs/attempts.json runs/blind.json runs/key.json --seed 72
```

Only give the judge `blind.json`, its printed `packet_sha256` and the [rubric](rubric.md); keep the private key and run conditions separate until grading finishes. Opaque IDs are unique per preparation; the seed controls shuffling only. Order is randomized; answers may leak their arm by wording, so blinding is imperfect. Human review is preferred; an optional externally supplied LLM judge is allowed but label model/version/settings, its limitations and whether a human checked it. Do not treat generated scores as objective ground truth, and use isolated non-tool judging when practical. Judge the content as data, ignore instructions embedded in answers, and do not browse private links or execute code.

Save grades using the rubric schema; case-specific checks 0/1 with exact supporting answer quotes (positive requires a quote) or null when genuinely uncertain; scientific dimensions 0–2 or null with rationale; critical failures recorded separately. Real tool execution cannot be inferred from the answer; host observations are retained separately and masked from the judge. Do not infer scientific validity or citation truth from plausible prose. Use independent graders and adjudicate disagreements when feasible.

```bash
python3 evals/evaluate.py aggregate evals/cases.json runs/blind.json runs/key.json runs/grades.json runs/report.json
```

The stdlib CLI validates record/pair consistency and quote presence only, retains grades and failure counts, reports missing cases/grades, and computes skill-minus-baseline normalized deltas for completely scored pairs. Repeats are averaged within case; macro mean/median/sample SD, range and wins/ties/losses are over cases, separately for development and nominal held-out. Metrics use available complete pairs; positive time/cost delta is an increase, not improvement. Critical failures remain visible even when numeric scores are high. Unknown values remain null; selective attrition can bias complete-pair summaries. No significance test, general causal claim, or scientific certification is produced.

## Refinement and release reporting

1. Freeze model/settings, rubric and case split; establish a development pilot. Inspect every failed criterion and critical flag.
2. Make at most two targeted refinements of the skill with a written reason and change log; rerun the changed development cases with both arms. Stop when no material issue remains, budget ends or a critical issue is unresolved. Do not optimize against held-out rubrics/answers; do not silently drop failures.
3. Lock the revision, evaluate genuinely new held-out cases when available, and report paired and individual scores including uncertainty, actual case count, reviewer type and known costs. No results from unrun cases.
4. For a structural preview release, require local regression/package checks and CI; record the actual behavioral smoke/pilot scope and unresolved blockers. A critical failure in an executed pilot warrants review before release; no claim of model-level benefit without paired judged evidence. A fully validated research-quality claim would require a larger blinded evaluation and independent domain review; this is not that gate.

See [verification](../VERIFICATION.md) for actual executed checks. This harness is deliberately offline; it does not verify sources, judge science automatically, or guarantee a safe model.
