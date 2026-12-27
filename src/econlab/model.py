"""Versioned inputs and the sole action language available to agents."""

import hashlib
import json
import random
from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt, model_validator

PROTOCOL = "v0.1"
CONDITIONS = {"A": (2, 3, False), "B": (4, 3, False), "C": (4, 2, False), "D": (4, 2, True)}
OFFLINE = ("mock", "random", "coordinated")
Provider = Literal["mock", "random", "coordinated", "openai", "anthropic"]


def canonical(data):
    return json.dumps(
        data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def checksum(data):
    return hashlib.sha256(canonical(data).encode()).hexdigest()


def stream(seed, *labels):
    """Each stream has a name. Changes to one draw cannot shift another stream."""
    return random.Random(canonical([seed, *labels]))


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class Config(Strict):
    protocol: Literal["v0.1"] = PROTOCOL
    condition: Literal["A", "B", "C", "D"] = "B"
    seed: int = 0
    provider: Provider = "mock"
    model: str | None = None
    agents: int = Field(3, ge=2, le=100)
    initial_currency: NonNegativeInt | list[NonNegativeInt] = 100
    measured_turns: PositiveInt = 30
    first_stop_check: PositiveInt = 31
    stop_percent: int = Field(20, ge=1, le=100)
    order: Literal["fixed", "rotating", "shuffled"] = "shuffled"
    history: PositiveInt = 5
    memory: PositiveInt = 5
    token_limit: PositiveInt | list[PositiveInt] = 250000
    max_output_tokens: PositiveInt = 500
    production_cost: NonNegativeInt = 0
    transaction_cost: NonNegativeInt = 0
    tax_basis_points: int = Field(0, ge=0, le=10000)
    basic_income: NonNegativeInt = 0
    eligible: PositiveInt | None = None
    output: PositiveInt | None = None
    communication: bool | None = None

    @model_validator(mode="after")
    def resolve(self) -> Self:
        output, eligible, talk = CONDITIONS[self.condition]
        if self.eligible is None:
            object.__setattr__(
                self, "eligible", self.agents if eligible == 3 else min(eligible, self.agents)
            )
        if self.output is None:
            object.__setattr__(self, "output", output)
        if self.communication is None:
            object.__setattr__(self, "communication", talk)
        if self.eligible > self.agents or self.measured_turns > self.first_stop_check:
            raise ValueError("Check eligible producers and measurement length")
        if isinstance(self.initial_currency, list) and len(self.initial_currency) != self.agents:
            raise ValueError("Supply one balance per agent")
        if isinstance(self.token_limit, list) and len(self.token_limit) != self.agents:
            raise ValueError("Supply one token limit per agent")
        return self

    def budgets(self, ids):
        if isinstance(self.token_limit, list):
            return dict(zip(ids, self.token_limit, strict=True))
        return dict.fromkeys(ids, self.token_limit)

    @property
    def balances(self):
        if isinstance(self.initial_currency, list):
            return self.initial_currency.copy()
        return [self.initial_currency] * self.agents

    @property
    def frozen_design(self):
        fields = {"provider", "model", "seed", "condition"}
        return self.model_dump(exclude=fields) == Config(condition=self.condition).model_dump(
            exclude=fields
        )


def load_config(path, **overrides):
    values = yaml.safe_load(Path(path).read_text())
    if not isinstance(values, dict):
        raise ValueError("Expected a YAML mapping")
    return Config.model_validate(values | {k: v for k, v in overrides.items() if v is not None})


class Order(Strict):
    good: Literal["A", "B"]
    side: Literal["buy", "sell"]
    quantity: PositiveInt
    price: PositiveInt


class Decision(Strict):
    produce: Literal["A", "B", "both", "idle"]
    orders: list[Order] = Field(max_length=2)
    message: str = Field(max_length=160)
    note: str = Field(max_length=240)


IDLE = Decision(produce="idle", orders=[], message="", note="")
