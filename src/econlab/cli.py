"""Local CLI. Network calls require both a live provider and an explicit spending limit."""

import argparse
import json
import sqlite3
from decimal import Decimal
from pathlib import Path

import yaml

from .benchmark import KEYS, suite, write_csv
from .model import OFFLINE, PROTOCOL, Config, load_config
from .providers import NANO, RATES, Live, rates
from .runner import run
from .storage import database, get, replay


def arguments():
    parser = argparse.ArgumentParser(prog="econlab")
    parser.add_argument("--db", default="runs/lab.sqlite", help="SQLite journal path")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in (
        "run",
        "estimate",
        "validate",
        "benchmark",
        "pilot",
        "inspect",
        "replay",
        "rerun",
        "compare",
        "export",
    ):
        p = sub.add_parser(name)
        if name in ("validate", "estimate", "run"):
            p.add_argument("config")
            p.add_argument("--condition", choices=list("ABCD"))
            p.add_argument("--seed", type=int)
            p.add_argument("--provider", choices=(*OFFLINE, *RATES))
        elif name in ("benchmark", "pilot"):
            p.add_argument("--protocol", default=PROTOCOL, choices=[PROTOCOL])
            p.add_argument("--out", default="runs/" + name)
            if name == "pilot":
                p.add_argument("--provider", required=True, choices=list(RATES))
        elif name == "compare":
            p.add_argument("ids", nargs="+")
        else:
            p.add_argument("id")
        if name in ("run", "pilot", "rerun"):
            p.add_argument(
                "--budget-usd",
                type=Decimal,
                help="Opt into live calls. Maximum 10 USD per command.",
            )
        if name == "replay":
            p.add_argument("--verify", action="store_true", help="Always verify every turn")
        if name == "export":
            p.add_argument("--format", choices=["csv"], default="csv")
            p.add_argument("--out", default="runs/exports")
    return parser.parse_args()


def budget(args):
    value = args.budget_usd
    if value is None or not value.is_finite() or not 0 < value <= 10:
        raise ValueError("Live inference needs --budget-usd greater than 0 and at most 10")
    return int(value * NANO)


def inspect(db, uid):
    row = dict(get(db, uid))
    totals = db.execute(
        """SELECT COUNT(*) AS decisions, SUM(input_tokens) AS input_tokens,
       SUM(output_tokens) AS output_tokens,SUM(cost_nano) AS cost_nano,
       AVG(latency_ms) AS mean_latency_ms FROM decisions WHERE run=?""",
        (uid,),
    ).fetchone()
    return (
        row
        | dict(totals)
        | {"config": json.loads(row["config"]), "summary": json.loads(row["summary"] or "{}")}
    )


def execute(args):
    cmd = args.command
    if cmd in ("validate", "estimate", "run"):
        c = load_config(
            args.config, provider=args.provider, condition=args.condition, seed=args.seed
        )
        if c.provider in RATES:
            model, (pin, pout) = rates(c)
        else:
            model, pin, pout = c.provider, 0, 0
        if cmd == "validate":
            return {"config": c.model_dump(), "frozen_design": c.frozen_design, "model": model}
        if cmd == "estimate":
            calls = c.agents * (c.first_stop_check - 1 + 100 / c.stop_percent)
            return {
                "expected_calls": calls,
                "model": model,
                "assumed_input": 1500,
                "assumed_output": 250,
                "estimated_usd": calls * (1500 * pin + 250 * pout) / NANO,
            }
    with database(args.db) as db:
        if cmd == "benchmark":
            return suite(db, args.out)
        if cmd == "pilot":
            ceiling = budget(args)
            return suite(
                db, args.out, providers=[args.provider], agent_factory=Live, nano_budget=ceiling
            )
        if cmd == "rerun":
            c = Config.model_validate_json(get(db, args.id)["config"])
        if cmd in ("run", "rerun"):
            if c.provider in RATES:
                ceiling = budget(args)
                return run(db, c, agent=Live(c), nano_budget=ceiling)
            return run(db, c)
        if cmd == "inspect":
            return inspect(db, args.id)
        if cmd == "compare":
            result = []
            for uid in args.ids:
                row = inspect(db, uid)
                result.append(
                    {
                        "id": uid,
                        "condition": row["config"]["condition"],
                        "model": row["model"],
                        "status": row["status"],
                    }
                    | {k: row["summary"].get(k) for k in ("complete", *KEYS)}
                )
            return result
        if cmd == "replay":
            return replay(db, args.id)
        if cmd == "export":
            get(db, args.id)
            path = Path(args.out) / args.id
            for table in (
                "agents",
                "metrics",
                "turns",
                "events",
                "transactions",
                "snapshots",
                "decisions",
                "memory",
                "prompts",
                "inference_usage",
            ):
                cursor = db.execute(f"SELECT * FROM {table} WHERE run=?", (args.id,))
                values = [dict(r) for r in cursor]
                if values:
                    write_csv(path / (table + ".csv"), values)
            write_csv(path / "experiments.csv", [dict(get(db, args.id))])
            return {"output": str(path)}


def main():
    try:
        value = execute(arguments())
        print(json.dumps(value, indent=2))
        if isinstance(value, dict) and (
            value.get("status") == "interrupted" or value.get("interrupted")
        ):
            raise SystemExit(2)
    except (ValueError, OSError, sqlite3.Error, ImportError, yaml.YAMLError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
