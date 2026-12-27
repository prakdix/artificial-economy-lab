"""Explicit reference policies. They cannot inspect the engine state."""

from dataclasses import dataclass
from typing import Protocol

from .model import IDLE, Decision, Order, stream


@dataclass
class Reply:
    proposal: object
    response: object
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_nano: int = 0
    failure: str | None = None


class AgentProvider(Protocol):
    model: str
    instructions: str

    def decide(self, obs: dict, remaining_tokens: int, remaining_nano: int) -> Reply: ...


def policy(name, seed, o):
    i = o["id"]
    eligible = o["eligible"]
    rng = stream(seed, "policy", o["turn"], i)
    if i not in eligible:
        choice = "idle"
    elif name == "mock":
        choice = "both"
    elif name == "coordinated":
        k = eligible.index(i)
        choice = "both" if k == len(eligible) - 1 and len(eligible) % 2 else o["goods"][k % 2]
    else:
        choice = rng.choice(["A", "B", "both"])
    funds = o["cash"]
    if choice != "idle":
        if funds < o["production_cost"]:
            return IDLE
        funds -= o["production_cost"]
    orders = []
    if name == "coordinated" and choice in ("A", "B"):
        q = o["output"] // 2
        if q and funds >= q * (1 + o["transaction_cost"]):
            orders = [
                Order(good=g, side="sell" if choice == g else "buy", price=1, quantity=q)
                for g in ("A", "B")
            ]
    if name == "random":
        for g in o["goods"]:
            stock = o["output"] if choice == g else int(choice == "both")
            price = rng.randint(1, 5)
            unit = price + o["transaction_cost"]
            sides = ["skip"]
            if stock:
                sides.append("sell")
            if funds >= unit:
                sides.append("buy")
            side = rng.choice(sides)
            if side == "skip":
                continue
            maximum = stock if side == "sell" else min(funds // unit, o["output"])
            q = rng.randint(1, maximum)
            orders.append(Order(good=g, side=side, price=price, quantity=q))
            if side == "buy":
                funds -= unit * q
    return Decision(produce=choice, orders=orders, message="", note="")


class Baseline:
    def __init__(self, c):
        self.name = c.provider
        self.seed = c.seed
        self.model = "offline/" + self.name + "/1"
        self.instructions = "Deterministic offline policy: " + self.model

    def decide(self, obs, remaining_tokens, remaining_nano):
        decision = policy(self.name, self.seed, obs).model_dump()
        return Reply(decision, decision, self.model)
