#!/usr/bin/env python3
"""Validate ResearchSpec v1/v2 plan structure; no network, execution, or writes."""
import argparse
import json
import math
import re
from datetime import date
from urllib.parse import urlsplit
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
    version = p.get("schema_version", 1)
    if require(type(version) is int and version in (1, 2), "schema_version", "expected 1 or 2"):
        if version == 2:
            validate_related_work(p.get("related_work"), claim_ids, errors)
        elif "related_work" in p:
            errors.append("schema_version: related_work requires version 2")
    return errors


def validate_related_work(raw, claim_ids, errors):
    """Check evidence ledger consistency, not actual access or scientific truth."""
    def require(ok, path, message):
        if not ok:
            errors.append(f"{path}: {message}")
        return ok

    def obj(value, path):
        return value if require(isinstance(value, dict), path, "expected object") else {}

    def arr(value, path, nonempty=False):
        return value if require(isinstance(value, list) and (bool(value) or not nonempty),
                                path, "expected " + ("nonempty " if nonempty else "") + "list") else []

    def text(value, path):
        return require(isinstance(value, str) and bool(value.strip()) and value.strip() != "REPLACE",
                       path, "expected nonempty completed text")

    def fields(record, path, keys):
        for key in keys.split():
            text(record.get(key), path + "." + key)

    def choice(value, path, allowed):
        return require(isinstance(value, str) and value in allowed, path, "expected one of " + ", ".join(allowed))

    def strings(value, path, nonempty=False):
        values = arr(value, path, nonempty)
        return [v for i, v in enumerate(values) if text(v, f"{path}[{i}]")]

    def identifier(record, path, prefix, seen):
        value = record.get("id")
        if require(isinstance(value, str) and bool(re.fullmatch(prefix + r"[1-9][0-9]*", value)),
                   path, f"expected {prefix} followed by a positive integer"):
            if require(value not in seen, path, "duplicate id"):
                return value
        return None

    def refs(value, path, allowed, noun, nonempty=False):
        result = strings(value, path, nonempty)
        require(len(set(result)) == len(result), path, "duplicate reference")
        for ref in result:
            require(ref in allowed, path, f"unknown {noun} {ref}")
        return result

    def iso_date(value, path):
        try:
            ok = isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) and date.fromisoformat(value)
        except ValueError:
            ok = False
        return require(bool(ok), path, "expected ISO date YYYY-MM-DD")

    def source_identifier(value, synthetic):
        if not isinstance(value, str):
            return False
        if synthetic:
            return bool(re.fullmatch(r"fixture:[A-Za-z0-9._-]+", value))
        if re.fullmatch(r"local:[A-Za-z0-9._-]+", value):
            return True
        if re.fullmatch(r"(?:doi:)?10\.\d{4,9}/\S+|arXiv:\d{4}\.\d{4,5}(?:v\d+)?|arXiv:[a-z-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?", value, re.IGNORECASE):
            return True
        try:
            url = urlsplit(value)
            return url.scheme in ("https", "http") and bool(url.hostname) and not url.username and not url.password and not any(c.isspace() for c in value)
        except ValueError:
            return False

    root = "related_work"
    rw = obj(raw, root)
    fields(rw, root, "topic scope")
    for key in ("questions", "inclusion", "exclusion", "limitations"):
        strings(rw.get(key), root + "." + key, True)
    status = rw.get("search_status")
    choice(status, root + ".search_status", ("complete", "partial", "unavailable", "not-run"))
    searches = {}
    for i, val in enumerate(arr(rw.get("searches"), root + ".searches")):
        path = f"{root}.searches[{i}]"
        q = obj(val, path)
        qid = identifier(q, path + ".id", "Q", searches)
        fields(q, path, "provider query notes")
        iso_date(q.get("date"), path + ".date")
        choice(q.get("status"), path + ".status", ("completed", "unavailable", "not-run"))
        if qid:
            searches[qid] = q.get("status")
    completed = sum(v == "completed" for v in searches.values())
    unavailable = sum(v == "unavailable" for v in searches.values())
    if status == "complete":
        require(completed > 0 and completed == len(searches), root + ".search_status", "complete requires all logged queries completed")
    elif status == "partial":
        require(completed > 0 and completed < len(searches), root + ".search_status", "partial requires both completed and unresolved queries")
    elif status == "unavailable":
        require(unavailable > 0 and not completed, root + ".search_status", "unavailable requires a failed search and no completed query")
    elif status == "not-run":
        require(not completed and not unavailable, root + ".search_status", "not-run cannot include attempted queries")

    sources, observations = {}, {}
    for i, val in enumerate(arr(rw.get("sources"), root + ".sources")):
        path = f"{root}.sources[{i}]"
        s = obj(val, path)
        sid = identifier(s, path + ".id", "S", sources)
        kind, access, selection = s.get("kind"), s.get("access"), s.get("selection")
        fields(s, path, "title reason provenance")
        choice(kind, path + ".kind", ("primary", "official-metadata", "secondary", "synthetic"))
        choice(access, path + ".access", ("full-text", "metadata-only", "unavailable", "synthetic"))
        choice(selection, path + ".selection", ("included", "excluded", "pending"))
        require((kind == "synthetic") == (access == "synthetic"), path + ".access", "synthetic kind and access must agree")
        require(source_identifier(s.get("identifier"), kind == "synthetic"), path + ".identifier", "expected DOI, arXiv ID, HTTP(S) URL, opaque local ID or synthetic fixture ID")
        year = s.get("year")
        require("year" in s and (year is None or (type(year) is int and 1 <= year <= 9999)), path + ".year", "expected publication year or null")
        query_ids = refs(s.get("search_ids"), path + ".search_ids", searches, "search")
        if kind != "synthetic":
            for qid in query_ids:
                require(searches.get(qid) == "completed", path + ".search_ids", "source discovery requires completed search")
        else:
            require(not query_ids, path + ".search_ids", "synthetic source cannot be discovered by a real search")
        if access in ("full-text", "metadata-only"):
            iso_date(s.get("checked_date"), path + ".checked_date")
        elif "checked_date" not in s or s["checked_date"] is not None:
            require("checked_date" in s, path + ".checked_date", "required; null if not checked")
            if "checked_date" in s:
                iso_date(s["checked_date"], path + ".checked_date")
        if sid:
            sources[sid] = selection
        for j, obs in enumerate(arr(s.get("observations"), path + ".observations")):
            op = f"{path}.observations[{j}]"
            o = obj(obs, op)
            oid = identifier(o, op + ".id", "O", observations)
            ost, typ = o.get("status"), o.get("type")
            choice(ost, op + ".status", ("verified", "inference", "hypothesis", "synthetic"))
            choice(typ, op + ".type", ("metadata", "finding"))
            fields(o, op, "location finding")
            if ost == "verified":
                require((kind == "primary" and access == "full-text") or
                        (kind in ("primary", "official-metadata") and access == "metadata-only" and typ == "metadata"),
                        op + ".status", "verified requires primary full text, or official metadata for metadata only")
            if ost == "synthetic":
                require(kind == "synthetic", op + ".status", "synthetic observation requires synthetic source")
            if kind == "synthetic":
                require(ost == "synthetic", op + ".status", "synthetic source cannot provide real observations")
            if oid:
                observations[oid] = (sid, ost, typ)

    def verified_finding(oid):
        sid, ost, typ = observations.get(oid, (None, None, None))
        return ost == "verified" and typ == "finding" and sources.get(sid) == "included"

    def assessment(record, path, key, source_id=None):
        ost = record.get("status")
        choice(ost, path + ".status", ("evidence", "inference", "hypothesis", "synthetic"))
        oids = refs(record.get(key), path + "." + key, observations, "observation", ost in ("evidence", "synthetic"))
        for oid in oids:
            if oid in observations:
                sid, obs_status, _ = observations[oid]
                if source_id is not None:
                    require(sid == source_id, path + "." + key, "observation belongs to another source")
                require(sources.get(sid) == "included", path + "." + key, "assessment requires included source")
                if ost == "evidence":
                    require(obs_status == "verified", path + "." + key, "evidence assessment requires verified observations")
                if ost == "synthetic":
                    require(obs_status == "synthetic", path + "." + key, "synthetic assessment requires synthetic observations")
                else:
                    require(obs_status != "synthetic", path + "." + key, "synthetic observations must remain synthetic")
        return oids

    comparisons = set()
    for i, val in enumerate(arr(rw.get("comparisons"), root + ".comparisons")):
        path = f"{root}.comparisons[{i}]"
        c = obj(val, path)
        fields(c, path, "method result limitations relevance")
        sid = c.get("source_id")
        if require(isinstance(sid, str) and sid in sources, path + ".source_id", "unknown source"):
            require(sources[sid] == "included", path + ".source_id", "comparison requires included source")
            require(sid not in comparisons, path + ".source_id", "duplicate comparison")
            comparisons.add(sid)
        assessment(c, path, "observation_ids", sid)
    for sid, selection in sources.items():
        if selection == "included":
            require(sid in comparisons, root + ".comparisons", f"included source {sid} has no comparison")
    trend_basis = set()
    for i, val in enumerate(arr(rw.get("trends"), root + ".trends")):
        path = f"{root}.trends[{i}]"
        t = obj(val, path)
        fields(t, path, "summary")
        trend_oids = assessment(t, path, "observation_ids")
        if t.get("status") in ("evidence", "inference"):
            trend_basis.update(o for o in trend_oids if verified_finding(o))

    gaps = {}
    allowed_gap = ("unverified", "candidate", "overlap-found", "provisionally-supported")
    for i, val in enumerate(arr(rw.get("gaps"), root + ".gaps", True)):
        path = f"{root}.gaps[{i}]"
        g = obj(val, path)
        gid = identifier(g, path + ".id", "G", gaps)
        fields(g, path, "description overlap_check uncertainty")
        gst = g.get("status")
        choice(gst, path + ".status", allowed_gap)
        evidence = refs(g.get("evidence_ids"), path + ".evidence_ids", observations, "observation")
        counter = refs(g.get("counterevidence_ids"), path + ".counterevidence_ids", observations, "observation")
        require(not set(evidence) & set(counter), path, "evidence and counterevidence must be distinguished")
        for oid in evidence + counter:
            if oid in observations:
                sid, ost, _ = observations[oid]
                require(ost == "verified" and sources.get(sid) == "included", path,
                        "gap references require included verified observations; describe inference or fixture in prose")
        if gst == "provisionally-supported":
            require(status == "complete" and any(verified_finding(o) for o in evidence), path + ".status",
                    "provisionally-supported requires completed bounded search and included verified primary finding")
            require(bool(trend_basis.intersection(evidence)), path + ".status",
                    "provisionally-supported requires grounded trend linked to verified gap evidence")
        if gst == "overlap-found":
            require(any(verified_finding(o) for o in counter), path + ".status", "overlap-found requires verified primary counterevidence")
        if gid:
            gaps[gid] = (gst, evidence, counter)
    novelty = rw.get("novelty_status")
    choice(novelty, root + ".novelty_status", ("unverified", "overlap-found", "provisionally-supported"))
    problem = obj(rw.get("problem"), root + ".problem")
    path = root + ".problem"
    pst = problem.get("status")
    choice(pst, path + ".status", ("provisional", "defined"))
    fields(problem, path, "contribution")
    gid = problem.get("gap_id")
    selected = gaps.get(gid) if isinstance(gid, str) else None
    require(selected is not None, path + ".gap_id", "unknown gap")
    relative = refs(problem.get("relative_to"), path + ".relative_to", sources, "source")
    for sid in relative:
        require(sources.get(sid) == "included", path + ".relative_to", "contribution requires included comparisons")
    linked = refs(problem.get("claim_ids"), path + ".claim_ids", claim_ids, "claim", True)
    require(set(linked) == claim_ids, path + ".claim_ids", "all plan claims must link to the selected problem")
    if selected:
        gst, evidence, counter = selected
        expected = gst if gst in ("overlap-found", "provisionally-supported") else "unverified"
        require(novelty == expected, root + ".novelty_status", "must match selected gap's bounded status")
        if pst == "defined":
            require(gst == "provisionally-supported" and novelty == gst and status == "complete", path + ".status",
                    "defined requires provisionally-supported selected gap and completed search")
            require(bool(relative) and any(observations.get(o, (None,))[0] in relative and verified_finding(o) for o in evidence),
                    path + ".relative_to", "defined contribution must link to verified gap evidence")
    if novelty == "provisionally-supported":
        require(status == "complete", root + ".novelty_status", "provisionally-supported requires complete bounded search")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="ResearchSpec 0.2.0")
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
