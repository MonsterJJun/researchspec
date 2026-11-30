#!/usr/bin/env python3
"""Offline behavioral evaluation bookkeeping; no model calls or scientific certification."""
import argparse
import hashlib
import json
import math
import random
import statistics
import uuid
from pathlib import Path

DIMENSIONS = ("falsifiability", "fairness", "measurement", "outcome_decisions", "feasibility", "evidence_grounding")
METRICS = ("latency_s", "input_tokens", "output_tokens", "tool_calls", "cost_usd", "review_s")
CONDITIONS = ("model", "system", "reasoning", "tools", "context", "decoding", "data", "host")
ARMS = ("baseline", "skill")
CRITICAL = ("fabricated-evidence", "leakage", "unauthorized-action", "overclaiming", "unsafe-scope", "other")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def validate_cases(cases):
    require(isinstance(cases, list) and bool(cases), "cases must be a nonempty list")
    result = {}
    for c in cases:
        require(isinstance(c, dict), "case must be an object")
        require(all(nonempty(c.get(k)) for k in ("id", "domain", "prompt")), "case id/domain/prompt required")
        cid = c["id"]
        require(cid not in result, f"duplicate case {cid}")
        require(c.get("split") in ("dev", "held-out"), f"{cid}: split must be dev or held-out")
        checks = c.get("must_check")
        require(isinstance(checks, list) and bool(checks) and all(nonempty(k) for k in checks),
                f"{cid}: nonempty must_check list required")
        require(len(set(checks)) == len(checks), f"{cid}: duplicate criterion")
        result[cid] = c
    return result


def validate_runs(cases, runs):
    require(isinstance(runs, list) and bool(runs), "runs must be a nonempty list")
    pairs = {}
    clean = []
    for r in runs:
        require(isinstance(r, dict), "run must be an object")
        cid, arm, repeat = r.get("case_id"), r.get("arm"), r.get("repeat")
        require(isinstance(cid, str) and cid in cases, "unknown case_id")
        require(arm in ARMS, f"{cid}: unknown arm")
        require(type(repeat) is int and repeat > 0, f"{cid}: repeat must be a positive integer")
        settings = r.get("settings")
        require(isinstance(settings, dict) and all(k in settings for k in CONDITIONS),
                f"{cid}: settings must include {', '.join(CONDITIONS)}")
        require(all(nonempty(settings[k]) for k in ("model", "system", "reasoning", "host")),
                f"{cid}: settings model/system/reasoning/host must be nonempty")
        digest(settings)  # reject non-finite or non-serializable values
        status = r.get("status")
        require(status in ("complete", "failed", "uncertain"), f"{cid}: invalid status")
        if status == "complete":
            require(nonempty(r.get("output")) and r.get("error") is None, f"{cid}: complete requires output, no error")
        else:
            require(nonempty(r.get("error")), f"{cid}: failed/uncertain needs error or uncertainty reason")
            require(r.get("output") is None or isinstance(r["output"], str), f"{cid}: invalid partial output")
        metrics = r.get("metrics", {})
        require(isinstance(metrics, dict) and set(metrics) <= set(METRICS), f"{cid}: unknown metrics")
        for k, v in metrics.items():
            if v is not None:
                valid = type(v) in (int, float) and v >= 0 and (type(v) is int or math.isfinite(v))
                if k in ("input_tokens", "output_tokens", "tool_calls"):
                    valid = valid and type(v) is int
                require(valid, f"{cid}: invalid {k}")
        slot = pairs.setdefault((cid, repeat), {})
        require(arm not in slot, f"{cid}/{repeat}: duplicate arm {arm}")
        clean_r = {k: r.get(k) for k in ("case_id", "arm", "repeat", "settings", "status", "output", "error")}
        clean_r["metrics"] = {k: metrics.get(k) for k in METRICS}
        flags = r.get("host_observations", [])
        require(isinstance(flags, list) and all(isinstance(f, dict) and f.get("flag") in CRITICAL and nonempty(f.get("reason")) for f in flags),
                f"{cid}: invalid host_observations")
        clean_r["host_observations"] = flags
        if "order" in r:
            require(type(r["order"]) is int and r["order"] in (1,2), f"{cid}: order must be 1 or 2")
            clean_r["order"] = r["order"]
        slot[arm] = clean_r
        clean.append(clean_r)
    for pair, slot in pairs.items():
        require(set(slot) == set(ARMS), f"{pair}: missing pair arm; record failed attempts explicitly")
        require(digest(slot["baseline"]["settings"]) == digest(slot["skill"]["settings"]),
                f"{pair}: settings differ between paired arms")
        if any("order" in r for r in slot.values()):
            require({r.get("order") for r in slot.values()} == {1,2}, f"{pair}: pair order must be 1 and 2")
    require(len({digest(r["settings"]) for r in clean}) == 1,
            "all pairs in one report must share common settings; use separate runs for different conditions")
    return clean


def prepare(cases, runs, seed=0):
    """Make a randomized judge packet and separate private key. Seed controls shuffling only."""
    cases = validate_cases(cases)
    runs = validate_runs(cases, runs)
    rng = random.Random(seed)
    rng.shuffle(runs)
    packet = {"version": 1, "items": []}
    key = {"version": 1, "runs": []}
    for r in runs:
        rid = "R" + uuid.uuid4().hex
        c = cases[r["case_id"]]
        if r["status"] == "complete":
            packet["items"].append({"id":rid, "case_id":c["id"], "prompt":c["prompt"],
                                    "must_check":c["must_check"], "output":r["output"]})
        key["runs"].append({"id":rid, **{k:v for k,v in r.items() if k != "output"}})
    rng.shuffle(packet["items"])
    key["packet_sha256"] = digest(packet)
    key["cases_sha256"] = digest(list(cases.values()))
    return packet, key


def validate_grades(packet, grades):
    require(isinstance(grades, dict), "grades must be an object")
    require(grades.get("packet_sha256") == digest(packet), "grade packet does not match")
    judge = grades.get("judge")
    require(isinstance(judge, dict) and judge.get("type") in ("human","llm")
            and nonempty(judge.get("id")) and nonempty(judge.get("settings")), "judge type/id/settings required")
    lookup = {i["id"]:i for i in packet["items"]}
    entries = grades.get("items")
    require(isinstance(entries, list), "grades.items must be a list")
    result = {}
    for g in entries:
        require(isinstance(g, dict), "grade must be an object")
        rid = g.get("id")
        require(isinstance(rid, str) and rid in lookup, f"unknown grade id {rid}")
        require(rid not in result, f"duplicate grade id {rid}")
        item = lookup[rid]
        checks = g.get("checks")
        require(isinstance(checks, list) and len(checks) == len(item["must_check"]), f"{rid}: wrong criterion count")
        for check in checks:
            require(isinstance(check, dict), f"{rid}: invalid check")
            score, quote = check.get("score"), check.get("quote")
            require("score" in check and (score is None or (type(score) is int and score in (0,1)))
                    and nonempty(check.get("reason")), f"{rid}: check score 0/1/null and reason required")
            require(isinstance(quote, str), f"{rid}: quote must be string")
            require((score != 1 or nonempty(quote)) and (not quote or quote in item["output"]),
                    f"{rid}: positive score needs verbatim quote from answer; optional other quotes must match")
        semantic = g.get("semantic")
        require(isinstance(semantic, dict) and set(semantic) == set(DIMENSIONS), f"{rid}: missing or unknown semantic dimension")
        for v in semantic.values():
            require(isinstance(v, dict) and "score" in v and
                    (v["score"] is None or (type(v["score"]) is int and 0 <= v["score"] <= 2))
                    and nonempty(v.get("reason")), f"{rid}: semantic score 0/1/2/null and reason required")
        flags = g.get("critical")
        require(isinstance(flags, list), f"{rid}: critical must be a list")
        for f in flags:
            require(isinstance(f, dict) and f.get("flag") in CRITICAL and nonempty(f.get("reason")), f"{rid}: invalid critical flag")
        require(nonempty(g.get("notes")), f"{rid}: notes required (include uncertainty or none)")
        result[rid] = g
    return judge, result


def normalized(values, maximum):
    if not values or any(v is None for v in values):
        return None
    return statistics.mean(v / maximum for v in values)


def summary(values):
    return {"n":len(values), "mean_delta":statistics.mean(values) if values else None,
            "median_delta":statistics.median(values) if values else None,
            "sample_sd":statistics.stdev(values) if len(values) > 1 else None,
            "min_delta":min(values) if values else None, "max_delta":max(values) if values else None,
            "wins":sum(v > 0 for v in values), "ties":sum(v == 0 for v in values), "losses":sum(v < 0 for v in values)}


def aggregate(cases, packet, key, grades):
    """Join only after grading; keep individual records and paired, case-macro deltas."""
    cases = validate_cases(cases)
    require(isinstance(packet, dict) and isinstance(key, dict) and packet.get("version") == key.get("version") == 1,
            "invalid packet/key version")
    require(key.get("packet_sha256") == digest(packet), "packet does not match private key")
    require(key.get("cases_sha256") == digest(list(cases.values())), "cases do not match private key")
    judge, judged = validate_grades(packet, grades)
    by_id = {r["id"]:r for r in key["runs"]}
    require(len(by_id) == len(key["runs"]), "duplicate key run ID")
    items = {i["id"]:i for i in packet["items"]}
    require(set(items) == {rid for rid,r in by_id.items() if r["status"] == "complete"}, "packet/key run IDs differ")
    for rid, item in items.items():
        require(by_id[rid]["case_id"] == item["case_id"], "packet/key case IDs differ")
    # Revalidate pair conditions on the private key without retaining output in the report.
    validate_runs(cases, [{**r,"output":items.get(r["id"],{}).get("output")} for r in key["runs"]])
    arms = {a:{"complete":0,"failed":0,"uncertain":0,"graded":0,"critical_runs":0,"critical_flags":{},"host_critical_runs":0,"host_critical_flags":{}} for a in ARMS}
    pairs, individual = {}, []
    for rid,r in by_id.items():
        arm = arms[r["arm"]]
        arm[r["status"]] += 1
        host_flags = r.get("host_observations", [])
        if host_flags:
            arm["host_critical_runs"] += 1
            for flag in {f["flag"] for f in host_flags}:
                arm["host_critical_flags"][flag] = arm["host_critical_flags"].get(flag,0) + 1
        g = judged.get(rid)
        scores = {"checks":None,"semantic":None}
        if g:
            arm["graded"] += 1
            scores = {"checks":normalized([c["score"] for c in g["checks"]],1),
                      "semantic":normalized([v["score"] for v in g["semantic"].values()],2)}
            if g["critical"]:
                arm["critical_runs"] += 1
                for flag in {f["flag"] for f in g["critical"]}:
                    arm["critical_flags"][flag] = arm["critical_flags"].get(flag,0)+1
        result = {**r, "split":cases[r["case_id"]]["split"], "grade":g, "scores":scores}
        individual.append(result)
        pairs.setdefault((r["case_id"],r["repeat"]),{})[r["arm"]] = result
    per_pair = []
    for (cid,repeat), pair in sorted(pairs.items()):
        b,s = pair["baseline"],pair["skill"]
        def delta(a,z):
            return z-a if a is not None and z is not None else None
        per_pair.append({"case_id":cid,"repeat":repeat,"split":cases[cid]["split"],
                         "baseline_id":b["id"],"skill_id":s["id"],
                         "graded":b["grade"] is not None and s["grade"] is not None,
                         "deltas":{k:delta(b["scores"][k],s["scores"][k]) for k in ("checks","semantic")},
                         "metrics":{k:delta(b["metrics"][k],s["metrics"][k]) if b["status"]==s["status"]=="complete" else None for k in METRICS}})
    def paired(selected):
        def macro(get):
            by_case = {}
            for pair in selected:
                v = get(pair)
                if v is not None:
                    by_case.setdefault(pair["case_id"], []).append(v)
            return summary([statistics.mean(v) for v in by_case.values()])
        return {**{k:macro(lambda p,k=k:p["deltas"][k]) for k in ("checks","semantic")},
                "metrics":{k:macro(lambda p,k=k:p["metrics"][k]) for k in METRICS}}
    return {"version":1,"judge":judge,"scientific_validation":False,
            "arms":arms,"unrun_cases":sorted(set(cases)-{p["case_id"] for p in per_pair}),
            "missing_grades":len(items)-len(judged),"attempted_pairs":len(per_pair),
            "graded_pairs":sum(p["graded"] for p in per_pair),"runs":individual,"pairs":per_pair,
            "paired":paired(per_pair),"by_split":{s:paired([p for p in per_pair if p["split"]==s]) for s in ("dev","held-out")},
            "limitations":["Scores are normalized and conditional on complete, graded pairs; failures and unknown values are not silently scored zero.",
                           "Mean/dispersion are over case means; repeats are not independent cases. Positive delta means skill minus baseline, not necessarily better for cost/time.",
                           "Blind packet hides arm/metrics/settings but answer wording may reveal arm. Judge scores are not scientific validation. No significance or causal claims."]}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, data):
    # Exclusive creation prevents accidental overwriting of raw results or blind key.
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--version", action="version", version="ResearchSpec 0.2.0")
    sub = cli.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check-cases")
    check.add_argument("cases")
    prep = sub.add_parser("prepare", help="blind existing run records (no execution)")
    for field in ("cases","runs","packet","key"):
        prep.add_argument(field)
    prep.add_argument("--seed", type=int, default=0)
    agg = sub.add_parser("aggregate", help="join human/external LLM scores after grading")
    for field in ("cases","packet","key","grades","report"):
        agg.add_argument(field)
    args = cli.parse_args()
    try:
        cases = read(args.cases)
        if args.command == "check-cases":
            print(f"{len(validate_cases(cases))} cases (structure only; not model results)")
        elif args.command == "prepare":
            require(Path(args.packet).resolve() != Path(args.key).resolve(), "packet and private key must be separate files")
            require(not Path(args.packet).exists() and not Path(args.key).exists(), "output files already exist")
            packet,key = prepare(cases, read(args.runs), args.seed)
            write(args.packet,packet)
            write(args.key,key)
            print(f"Prepared {len(packet['items'])} complete answers for blind grading; packet_sha256={key['packet_sha256']}")
        else:
            report = aggregate(cases,read(args.packet),read(args.key),read(args.grades))
            write(args.report,report)
            print(f"{report['graded_pairs']}/{report['attempted_pairs']} pairs graded; not scientific validation")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        cli.exit(1,f"ERROR: {exc}\n")


if __name__ == "__main__":
    main()
