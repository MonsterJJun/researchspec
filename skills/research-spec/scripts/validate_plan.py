#!/usr/bin/env python3
"""Validate ResearchSpec v1 plan structure; no network, execution, or writes."""
import argparse
import json
import math
import re
from pathlib import Path


def validate(plan):
    errors = []

    def require(ok, path, message):
        if not ok:
            errors.append(f"{path}: {message}")
        return ok

    def obj(value, path):
        return value if require(isinstance(value, dict), path, "expected object") else {}

    def arr(value, path, nonempty=False):
        ok = isinstance(value, list) and (not nonempty or bool(value))
        return value if require(ok, path, "expected " + ("nonempty " if nonempty else "") + "list") else []

    def string(value, path):
        return require(isinstance(value, str) and bool(value.strip()) and value.strip() != "REPLACE",
                       path, "expected nonempty completed text")

    def fields(record, path, keys):
        for key in keys.split():
            string(record.get(key), f"{path}.{key}")

    def strings(value, path, nonempty=False):
        values = arr(value, path, nonempty)
        for i, value in enumerate(values):
            string(value, f"{path}[{i}]")
        return [v for v in values if isinstance(v, str)]

    def choice(value, path, allowed):
        require(isinstance(value, str) and value in allowed, path, "expected one of " + ", ".join(allowed))

    def positive(value, path):
        return require(type(value) is int and value > 0, path, "expected positive integer")

    def ident(record, path, prefix, seen):
        value = record.get("id")
        if not require(isinstance(value, str) and re.fullmatch(prefix + r"[1-9][0-9]*", value), path, f"expected {prefix} followed by a positive integer"):
            return None
        if not require(value not in seen, path, "duplicate id"):
            return None
        seen.add(value)
        return value

    p = obj(plan, "plan")
    fields(p, "plan", "title question scope novelty next_action")
    strings(p.get("assumptions"), "assumptions")
    for i, raw in enumerate(arr(p.get("evidence"), "evidence")):
        path = f"evidence[{i}]"
        e = obj(raw, path)
        fields(e, path, "source supports")
        choice(e.get("status"), path + ".status", ("verified", "user-reported", "unverified"))

    claim_ids, experiment_ids, covered, graph = set(), set(), set(), {}
    for i, raw in enumerate(arr(p.get("claims"), "claims", True)):
        path = f"claims[{i}]"
        c = obj(raw, path)
        ident(c, path + ".id", "C", claim_ids)
        fields(c, path, "hypothesis rival falsifier")

    total = 0
    for i, raw in enumerate(arr(p.get("experiments"), "experiments", True)):
        path = f"experiments[{i}]"
        e = obj(raw, path)
        eid = ident(e, path + ".id", "E", experiment_ids)
        stage = e.get("stage")
        choice(stage, path + ".stage", ("sanity", "pilot", "controlled", "mechanism", "confirmation"))
        choice(e.get("priority"), path + ".priority", ("required", "conditional"))
        claims = strings(e.get("claims"), path + ".claims", stage != "sanity")
        for c in claims:
            if require(c in claim_ids, path + ".claims", f"unknown claim {c}") and stage != "sanity":
                covered.add(c)
        deps = strings(e.get("depends_on"), path + ".depends_on")
        if eid:
            graph[eid] = deps
        if stage == "confirmation" or e.get("priority") == "conditional":
            require(bool(deps), path + ".depends_on", "confirmation/conditional experiments need dependencies")
        fields(e, path, "question why conditions comparator data analysis confounds artifacts gate")
        factors = [set(strings(e.get(k), path + "." + k, k != "nuisance"))
                   for k in ("scientific", "nuisance", "fixed")]
        require(not any(factors[a] & factors[b] for a, b in ((0, 1), (0, 2), (1, 2))), path, "factor groups overlap")
        fields(obj(e.get("predictions"), path + ".predictions"), path + ".predictions", "hypothesis rival")
        metric = obj(e.get("metric"), path + ".metric")
        fields(metric, path + ".metric", "name unit criterion")
        choice(metric.get("direction"), path + ".metric.direction", ("higher", "lower", "target"))
        fields(obj(e.get("outcomes"), path + ".outcomes"), path + ".outcomes", "supportive contradictory inconclusive")
        good = [positive(e.get(k), path + "." + k) for k in ("configurations", "seeds", "runs")]
        if all(good):
            expected = e["configurations"] * e["seeds"]
            require(e["runs"] == expected, path + ".runs", f"expected {expected}")
            total += expected

    for c in sorted(claim_ids - covered):
        errors.append(f"claims: {c} has no direct non-sanity test")
    for eid, deps in graph.items():
        for dep in deps:
            require(dep in experiment_ids, eid + ".depends_on", f"unknown experiment {dep}")
    # Kahn's algorithm avoids recursion on long dependency chains.
    remaining = {eid: set(d for d in deps if d in graph) for eid, deps in graph.items()}
    while remaining:
        ready = {eid for eid, deps in remaining.items() if not deps}
        if not ready:
            errors.append("experiments: circular dependencies")
            break
        remaining = {eid: deps - ready for eid, deps in remaining.items() if eid not in ready}

    budget = obj(p.get("budget"), "budget")
    fields(budget, "budget", "notes")
    if require("max_runs" in budget, "budget.max_runs", "required"):
        cap = budget["max_runs"]
        if cap is not None and positive(cap, "budget.max_runs"):
            require(total <= cap, "budget.max_runs", f"planned {total} exceeds cap {cap}")
    if require("gpu_hours" in budget, "budget.gpu_hours", "required"):
        hours = budget["gpu_hours"]
        require(hours is None or (type(hours) in (int, float) and hours >= 0 and (type(hours) is int or math.isfinite(hours))),
                "budget.gpu_hours", "expected nonnegative finite number or null")
    review = obj(p.get("review"), "review")
    choice(review.get("status"), "review.status", ("ready-for-pilot", "needs-redesign", "blocked"))
    for k in ("issues", "changes", "limitations"):
        strings(review.get(k), "review." + k, k == "limitations")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        errors = validate(json.loads(args.plan.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Cannot read plan: {exc}\n")
    if errors:
        parser.exit(1, "INVALID\n" + "\n".join("- " + e for e in errors) + "\n")
    print("VALID (structure only; scientific review still required)")


if __name__ == "__main__":
    main()
