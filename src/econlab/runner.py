"""Collect independent proposals from frozen observations, then commit one turn."""

from copy import deepcopy
from time import perf_counter

from . import storage
from .baselines import Baseline
from .engine import observe, schedule, settle
from .metrics import measure, summarize
from .model import OFFLINE, canonical


def run(db, c, *, suite=None, agent=None, nano_budget=0):
    if agent is None:
        if c.provider not in OFFLINE:
            raise ValueError("Select an explicit live adapter and budget")
        agent = Baseline(c)
    uid, state = storage.start(db, c, agent, suite)
    ids = sorted(state["cash"])
    remaining = c.budgets(state["cash"])
    steps = []
    cost = 0
    reason = None
    while True:
        plan = schedule(c, ids, len(steps) + 1)
        records = {}
        for i in plan["priority"]:
            obs = observe(c, state, plan, i)
            start = perf_counter()
            reply = agent.decide(deepcopy(obs), remaining[i], nano_budget - cost)
            records[i] = (obs, reply, round((perf_counter() - start) * 1000, 3))
            remaining[i] -= reply.input_tokens + reply.output_tokens
            cost += reply.cost_nano
            if reply.failure in (
                "token_limit",
                "financial_limit",
                "provider_error",
                "usage_unknown",
            ):
                reason = reply.failure
            if remaining[i] < 0 or cost > nano_budget:
                reason = "token_limit" if remaining[i] < 0 else "financial_limit"
            if reason:
                break
        if reason:
            storage.save(db, uid, plan, state, None, None, records)
            break
        proposals = {i: r.proposal for i, (_, r, _) in records.items()}
        failures = {i: r.failure for i, (_, r, _) in records.items() if r.failure}
        state, outcome = settle(c, state, plan, proposals, failures)
        metrics = measure(c, state, plan, outcome)
        storage.save(db, uid, plan, state, outcome, metrics, records)
        steps.append(storage.step(state, plan, metrics))
        if plan["stop"]:
            break
    stats = summarize(c, steps)
    status = "interrupted" if reason else "complete"
    with db:
        db.execute(
            "UPDATE experiments SET status=?,reason=?,summary=? WHERE id=?",
            (status, reason, canonical(stats), uid),
        )
    return {
        "id": uid,
        "condition": c.condition,
        "provider": c.provider,
        "seed": c.seed,
        "status": status,
        "reason": reason,
        "turns": len(steps),
        "cost_nano": cost,
        "summary": stats,
    }
