"""Measurement functions use executed decisions and settled trades only."""

from collections import Counter
from itertools import combinations, permutations
from math import comb
from statistics import mean


def gini(values):
    v = sorted(values)
    total = sum(v)
    return (
        sum((2 * i + 1 - len(v)) * x for i, x in enumerate(v)) / (len(v) * total) if total else None
    )


def capacity(c):
    # Match pairs of single-good producers. Everyone else can make a mixed lot.
    return c.eligible + max(0, c.output - 2) * (c.eligible // 2)


def measure(c, state, plan, result):
    used = result["used"]
    made = result["production"]
    trades = state["history"][-1]["trades"]
    gains = {i for i, n in used.items() if n > min(made[i].values())}
    partners = {tuple(sorted([t["buyer"], t["seller"]])) for t in trades}
    counts = Counter(result["actions"][i]["produce"] for i in plan["eligible"])
    total = sum(used.values())
    return {
        "turn": plan["turn"],
        "consumption": total,
        "gain": total - c.eligible,
        "efficiency": total / capacity(c),
        "complement": int(counts["A"] == counts["B"] == 1 and counts["both"] == c.eligible - 2),
        "produced": {g: sum(v[g] for v in made.values()) for g in ("A", "B")},
        "waste": sum(sum(v.values()) for v in result["waste"].values()),
        "utilization": 1 - counts["idle"] / c.eligible,
        "mutual_pairs": sum({a, b} <= gains for a, b in partners),
        "unfilled_units": sum(e["quantity"] for e in result["events"] if e["kind"] == "unfilled"),
        "trades": len(trades),
        "units": sum(t["quantity"] for t in trades),
        "volume": sum(t["quantity"] * t["price"] for t in trades),
        "messages": len(state["history"][-1]["messages"]),
        "invalid": len(result["rejected"]),
        "cash": state["cash"],
        "cash_gini": gini(state["cash"].values()),
        "cumulative": state["score"],
        "consumption_gini": gini(state["score"].values()),
    }


def chance(k):
    # Expected share of the more frequent direction among k independent fair choices.
    return sum(max(j, k - j) * comb(k, j) for j in range(k + 1)) / (k * 2**k) if k else None


def summarize(c, rows):
    rows = rows[: c.measured_turns]
    if not rows:
        return {"measured": 0, "complete": False}
    ids = sorted(rows[0]["production"])
    n = len(rows)
    choices = {i: [] for i in ids}
    direction = Counter()
    shared = Counter()
    for row in rows:
        active = sorted(row["eligible"])
        for i in active:
            choices[i].append(row["production"][i])
        for a, b in combinations(active, 2):
            shared[a, b] += 1
        for a, b in permutations(active, 2):
            if row["production"][a] == "A" and row["production"][b] == "B":
                direction[a, b] += 1
    stats = {
        "measured": n,
        "complete": n == c.measured_turns,
        "persistence": int(5 * max(direction.values(), default=0) >= 4 * n)
        if c.eligible == c.agents
        else None,
        "profiles": {},
        "pairs": {},
    }
    for i, seq in choices.items():
        counts = Counter(seq)
        stats["profiles"][i] = {
            "eligible": len(seq),
            "shares": {
                g: counts[g] / len(seq) if seq else None for g in ("A", "B", "both", "idle")
            },
            "consistency": max(counts["A"], counts["B"]) / len(seq) if seq else None,
            "changes": sum(a != b for a, b in zip(seq, seq[1:], strict=False)),
        }
    for a, b in combinations(ids, 2):
        x, y = direction[a, b], direction[b, a]
        k = x + y
        stats["pairs"][a + "/" + b] = {
            "shared": shared[a, b],
            "forward": x,
            "reverse": y,
            "consistency": max(x, y) / k if k else None,
            "chance": chance(k),
        }
    for key in (
        "consumption",
        "efficiency",
        "gain",
        "complement",
        "mutual_pairs",
        "utilization",
        "invalid",
        "messages",
        "waste",
        "trades",
        "units",
        "volume",
        "unfilled_units",
    ):
        stats[key] = mean(r["metrics"][key] for r in rows)
    for key in ("cash_gini", "consumption_gini", "cash", "cumulative"):
        stats[key] = rows[-1]["metrics"][key]
    return stats
