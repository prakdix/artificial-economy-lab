import pytest

from econlab.baselines import Reply
from econlab.engine import initial, schedule, settle, validate
from econlab.model import IDLE, Config
from econlab.runner import run
from econlab.storage import database


@pytest.mark.parametrize("order,winners", [("fixed", ["P1", "P1"]), ("rotating", ["P1", "P2"])])
def test_tie_breaking(order, winners):
    c = Config(order=order)
    s = initial(c)
    for t, winner in enumerate(winners, 1):
        plan = schedule(c, sorted(s["cash"]), t)
        bid = {"good": "A", "price": 1, "side": "buy", "quantity": 1}
        buy = IDLE.model_dump() | {"orders": [bid]}
        sell = IDLE.model_dump() | {"produce": "A", "orders": [bid | {"side": "sell"}]}
        s, _ = settle(c, s, plan, {"P1": buy, "P2": buy, "P3": sell}, {})
        assert s["history"][-1]["trades"][0]["buyer"] == winner


def test_no_reuse_of_sale_proceeds():
    orders = [
        {"good": "A", "price": 20, "side": "sell", "quantity": 1},
        {"good": "B", "price": 10, "side": "buy", "quantity": 1},
    ]
    raw = IDLE.model_dump() | {"produce": "A", "orders": orders}
    assert validate(Config(), raw, True, 0) == (IDLE, "insufficient_funds")
    orders[0] = dict(orders[0], side="buy")
    assert validate(Config(), raw, True, 25) == (IDLE, "insufficient_funds")


def test_provider_mutations_cannot_leak(tmp_path):
    class Mutation:
        model = "test"
        instructions = "test"

        def decide(self, obs, remaining_tokens, remaining_nano):
            assert "private" not in obs["eligible"] and len(obs["history"]) == 0
            obs["history"].append("private")
            obs["eligible"].append("private")
            return Reply(IDLE.model_dump(), {}, self.model)

    c = Config(measured_turns=1, first_stop_check=1, stop_percent=100, token_limit=[500, 700, 900])
    with database(tmp_path / "test.sqlite") as db:
        run(db, c, agent=Mutation())
        assert sorted(row[0] for row in db.execute("SELECT token_limit FROM agents")) == [
            500,
            700,
            900,
        ]
