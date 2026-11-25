# Optional JSON plan contract (v1)

`assets/plan-template.json` is a shape example, not a valid completed study. Replace placeholders, preserve keys. Default output is Markdown; artifact mode is for machine-checkable projects. Validator performs structural checks, not expert review.

- `title`, `question`, `scope`, `assumptions` (list of strings), `evidence` (list of objects: `source`, `status` = verified/user-reported/unverified, `supports`), `novelty` (string stating status and closest comparison).
- `claims`: non-empty list of objects with `id` (C1...), `hypothesis`, `rival`, `falsifier`.
- `experiments`: non-empty list of objects with `id` (E1...), `claims` (claim IDs), `stage` (sanity/pilot/controlled/mechanism/confirmation), `priority` (required/conditional), `depends_on` (experiment IDs), `question`, `why`, `scientific`, `nuisance`, `fixed` (each a list of strings; scientific and fixed nonempty), `conditions`, `comparator`, `data`, `analysis`, `confounds`, `artifacts`, `predictions` (object with `hypothesis` and `rival`), `metric` (object with `name`, `unit`, `direction` = higher/lower/target, `criterion`), `configurations`, `seeds` (positive integers), `runs` (= product), `outcomes` (object with `supportive`, `contradictory`, `inconclusive`, each an explicit decision), `gate` (string).
- `budget`: `max_runs` (positive integer or null for unknown), `gpu_hours` (nonnegative number or null), `notes`. Count all planned experiments, including conditional ones, as an upper-bound allocation; list additional evaluation/compute costs in notes. In constrained plans revise or defer experiments rather than silently exceed budget.
- `review`: `status` (ready-for-pilot/needs-redesign/blocked), `issues` (list of strings), `changes` (list of strings), `limitations` (nonempty list).
- `next_action`: string.

All fields other than list/number fields above are nonempty strings. `evidence` may be empty only when no sources were supplied or verified; explain this in novelty/assumptions. Conditional follow-ups must declare dependencies and explicit gates; confirmation must depend on a prior experiment. All claims must have a direct non-sanity test. Use stable IDs, and preserve the original protocol when updating a plan. In the budget, null means unresolved, not zero. Reviewer should distinguish total planned trials from actual executed runs.
