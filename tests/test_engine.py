from itertools import product

import pytest
from hypothesis import given
from hypothesis import strategies as st

from econlab.baselines import policy
from econlab.engine import allocation, initial, observe, schedule, settle, validate
from econlab.metrics import capacity, chance, gini, measure, summarize
from econlab.model import IDLE, Config


def decision(choice, *orders, **kw):
    return (
        IDLE.model_dump()
        | {
            "produce": choice,
            "orders": [dict(good=g, side=s, quantity=q, price=p) for g, s, q, p in orders],
        }
        | kw
    )


@pytest.mark.parametrize(
    "condition,bound,random_gain",
    [("A", 3, None), ("B", 5, -2 / 9), ("C", 4, -4 / 9), ("D", 4, -4 / 9)],
)
def test_inclusive_benchmarks(condition, bound, random_gain):
    c = Config(condition=condition)
    s = initial(c)
    plan = schedule(c, sorted(s["cash"]), 1)
    outcomes = []
    for choices in product(["A", "B", "both"], repeat=c.eligible):
        plans = dict.fromkeys(s["cash"], decision("idle"))
        plans.update({i: decision(d) for i, d in zip(plan["eligible"], choices, strict=True)})
        world, result = settle(c, s, plan, plans, {})
        m = measure(c, world, plan, result)
        outcomes.append((min(m["produced"].values()), m["complement"]))
    assert max(x for x, _ in outcomes) == capacity(c) == bound
    assert sum(b for _, b in outcomes) / len(outcomes) == 2 / 9
    if random_gain is not None:
        assert sum(x - c.eligible for x, _ in outcomes) / len(outcomes) == pytest.approx(
            random_gain
        )
    for name, want in [("mock", c.eligible), ("coordinated", bound)]:
        actions = {i: policy(name, c.seed, observe(c, s, plan, i)).model_dump() for i in s["cash"]}
        world, result = settle(c, s, plan, actions, {})
        assert sum(world["score"].values()) == want
        assert result["rejected"] == {}


def test_rotation():
    ids = ["a", "b", "c"]
    c = Config(condition="D")
    a = [allocation(c, ids, t) for t in range(1, 31)]
    for i in ids:
        assert sum(i in p for p in a) == 20
    for pair in set(map(tuple, a)):
        turns = [i for i, p in enumerate(a) if tuple(p) == pair]
        assert len(turns) == 10
        assert max(b - a for a, b in zip(turns, turns[1:], strict=False)) <= 5
    for t in range(1, 31):
        p = schedule(c, ids, t)
        assert not p["stop"]
        assert p["next"] == allocation(c, ids, t + 1)
    assert schedule(Config(stop_percent=100), ids, 31)["stop"]


@pytest.mark.parametrize(
    "raw,reason",
    [
        (decision("A", ("A", "sell", 5, 1)), "oversell"),
        (decision("A", ("A", "sell", 1, 2), ("A", "buy", 1, 3)), "duplicate_good"),
        (decision("A", ("A", "sell", 1, 2), ("B", "buy", 1, 10)), "insufficient_funds"),
        (decision("A", message="hi"), "messages_disabled"),
        (decision("idle", ("A", "buy", 0, 1)), "schema"),
        (decision("idle", ("A", "buy", 1, False)), "schema"),
        (decision("idle", script="abc"), "schema"),
    ],
)
def test_invalid(raw, reason):
    actual, error = validate(Config(), raw, True, 9)
    assert actual == IDLE and error.startswith(reason)
    assert validate(Config(), decision("A"), False, 9)[1] == "no_input"


def test_partial_trade_tax_and_ubi():
    c = Config(production_cost=1, transaction_cost=2, tax_basis_points=2500, basic_income=9)
    state = initial(c)
    a, b, d = sorted(state["cash"])
    plan = schedule(c, [a, b, d], 1)
    world, log = settle(
        c,
        state,
        plan,
        {
            a: decision("A", ("A", "sell", 4, 3)),
            b: decision("B", ("A", "buy", 2, 6)),
            d: decision("idle"),
        },
        {},
    )
    assert world["cash"] == {a: 107, b: 89, d: 102}
    assert world["treasury"] == 2 and world["score"][b] == 2
    assert log["waste"][a] == {"A": 2, "B": 0}
    assert any(e["kind"] == "unfilled" and e["quantity"] == 2 for e in log["events"])


@given(st.integers(0, 9999), st.integers(0, 12), st.integers(0, 10000), st.integers(0, 9))
def test_conservation(seed, cost, tax, fee):
    c = Config(
        condition="D",
        seed=seed,
        production_cost=cost,
        transaction_cost=fee,
        tax_basis_points=tax,
        basic_income=3,
        initial_currency=[4, 12, 35],
    )
    state = initial(c)
    for t in range(1, 8):
        plan = schedule(c, sorted(state["cash"]), t)
        decisions = {
            i: policy("random", seed, observe(c, state, plan, i)).model_dump()
            for i in state["cash"]
        }
        new, log = settle(c, state, plan, decisions, {})
        assert not log["rejected"]
        assert sum(new["cash"].values()) + new["treasury"] == 51
        assert min(new["cash"].values()) >= 0
        for g in "AB":
            assert sum(v[g] for v in log["production"].values()) == sum(log["used"].values()) + sum(
                v[g] for v in log["waste"].values()
            )
        state = new


def test_metrics():
    assert chance(0) is None
    assert chance(1) == 1
    assert chance(10) == pytest.approx(0.623046875)
    assert gini([0, 0]) is None
    assert gini([0, 0, 1]) == pytest.approx(2 / 3)
    assert not summarize(Config(), [])["complete"]
