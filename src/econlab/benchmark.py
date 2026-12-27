"""Matched pilot comparisons. Uncertainty comes from whole matched seeds."""

import csv
from pathlib import Path
from statistics import mean
from uuid import uuid4

from .model import CONDITIONS, OFFLINE, Config, stream
from .runner import run
from .storage import replay

KEYS = ("persistence", "complement", "gain", "consumption", "efficiency", "trades", "invalid")
CONTRASTS = [("A", "B", "persistence"), ("B", "C", "gain"), ("C", "D", "efficiency")]


def matrix(seeds, providers):
    jobs = [(s, p, k) for s in seeds for p in providers for k in CONDITIONS]
    stream(0, "run-order").shuffle(jobs)
    return jobs


def report(rows):
    groups = []
    contrasts = []
    for provider in sorted({r["provider"] for r in rows}):
        matched = {}
        for condition in CONDITIONS:
            runs = [r for r in rows if r["provider"] == provider and r["condition"] == condition]
            by_seed = {r["seed"]: r["summary"] for r in runs if r["summary"]["complete"]}
            matched[condition] = by_seed
            group = {
                "provider": provider,
                "condition": condition,
                "eligible_runs": len(by_seed),
                "interrupted": sum(r["status"] == "interrupted" for r in runs),
            }
            for key in KEYS:
                vals = [s[key] for s in by_seed.values() if s[key] is not None]
                group[key] = round(mean(vals), 6) if vals else None
            groups.append(group)
        for a, b, key in CONTRASTS:
            seeds = sorted(matched[a].keys() & matched[b].keys())
            delta = [matched[b][s][key] - matched[a][s][key] for s in seeds]
            rng = stream(0, provider, key, "bootstrap")
            dist = (
                sorted(mean(rng.choices(delta, k=len(delta))) for _ in range(2000))
                if len(delta) > 1
                else []
            )
            contrasts.append(
                {
                    "provider": provider,
                    "contrast": b + "-" + a,
                    "metric": key,
                    "pairs": len(delta),
                    "difference": round(mean(delta), 6) if delta else None,
                    "lower": round(dist[49], 6) if dist else None,
                    "upper": round(dist[1949], 6) if dist else None,
                }
            )
    return groups, contrasts


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def suite(db, out, providers=OFFLINE, seeds=range(12), *, agent_factory=None, nano_budget=0):
    suite_id = uuid4().hex
    results = []
    spent = 0
    for seed, p, k in matrix(seeds, providers):
        c = Config(seed=seed, provider=p, condition=k)
        agent = agent_factory(c) if agent_factory else None
        result = run(db, c, suite=suite_id, agent=agent, nano_budget=nano_budget - spent)
        spent += result["cost_nano"]
        replay(db, result["id"])
        results.append(result)
        if result["reason"] in ("provider_error", "financial_limit", "usage_unknown"):
            break
    groups, contrasts = report(results)
    out = Path(out)
    write_csv(out / "conditions.csv", groups)
    write_csv(out / "comparisons.csv", contrasts)
    write_csv(
        out / "runs.csv",
        [
            {k: v for k, v in r.items() if k != "summary"}
            | {k: r["summary"].get(k) for k in ("complete", *KEYS)}
            for r in results
        ],
    )
    return {
        "suite": suite_id,
        "verified": len(results),
        "turns": sum(r["turns"] for r in results),
        "interrupted": sum(r["status"] == "interrupted" for r in results),
        "measured_runs": sum(r["summary"]["complete"] for r in results),
        "cost_nano": spent,
        "output": str(out),
    }
