import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from econlab.baselines import Baseline, Reply
from econlab.benchmark import report, suite
from econlab.cli import main
from econlab.engine import initial, observe, schedule, settle
from econlab.metrics import summarize
from econlab.model import IDLE, Config, canonical, load_config
from econlab.providers import NANO, Live
from econlab.runner import run
from econlab.storage import database, get, replay


@pytest.fixture
def db(tmp_path):
    with database(tmp_path / "local.sqlite") as conn:
        yield conn


def test_visibility():
    c = Config(condition="D")
    s = initial(c)
    ids = sorted(s["cash"])
    a, b, _ = ids
    for t in range(1, 9):
        plan = schedule(c, ids, t)
        inputs = {i: IDLE.model_dump() for i in ids}
        inputs[a] = inputs[a] | {"note": "private", "message": f"news{t}"}
        before = canonical(s)
        new, _ = settle(c, s, plan, inputs, {})
        assert canonical(s) == before
        s = new
    plan = schedule(c, ids, 9)
    other = observe(c, s, plan, b)
    assert "private" not in canonical(other)
    assert "private" in canonical(observe(c, s, plan, a))
    assert len(other["history"]) == 5
    assert other["history"][-1]["messages"] == {a: "news8"}
    assert not (
        {"stop", "token_limit", "model", "seed", "remaining_tokens", "priority"} & other.keys()
    )


def test_replay_no_provider_and_tampering(db, monkeypatch):
    c = Config(provider="random", condition="D")
    r = run(db, c)
    uid = r["id"]
    assert r["status"] == "complete" and get(db, uid)["protocol"] == "v0.1"
    other = run(db, c)
    assert other["id"] != uid
    monkeypatch.setattr(Baseline, "decide", lambda *a: pytest.fail("unexpected inference"))
    assert replay(db, other["id"])["checksum"] == replay(db, uid)["checksum"]
    db.execute("UPDATE snapshots SET checksum='wrong' WHERE run=? AND turn=1", (uid,))
    with pytest.raises(ValueError, match="turn 1"):
        replay(db, uid)


def test_fake_rejection_journal(db):
    agent = Mock(model="offline/fake", instructions="test")
    agent.decide.return_value = Reply({"produce": "forbidden"}, "response", "offline/fake")
    r = run(db, Config(first_stop_check=1, measured_turns=1, stop_percent=100), agent=agent)
    assert r["summary"]["invalid"] == 3 and r["summary"]["consumption"] == 0
    assert (
        db.execute("SELECT count(*) FROM decisions WHERE reason LIKE 'schema:%'").fetchone()[0] == 3
    )
    replay(db, r["id"])


@pytest.mark.parametrize("last,include", [(29, False), (30, True), (31, True)])
def test_budget_interrupt(db, last, include):
    c = Config(first_stop_check=32)
    fake = Mock(model="test", instructions="test")

    def decide(o, *args):
        if o["turn"] > last:
            return Reply(None, None, "test", failure="token_limit")
        return Reply(IDLE.model_dump(), {}, "test")

    fake.decide.side_effect = decide
    r = run(db, c, agent=fake)
    assert r["summary"]["complete"] == include
    assert r["status"] == "interrupted"
    assert replay(db, r["id"])["verified_turns"] == last
    assert report([r])[0][1]["eligible_runs"] == int(include)


def test_exact_threshold_and_pair_direction():
    c = Config()
    rows = []
    for t in range(30):
        prod = {"a": "A", "b": "B" if t < 24 else "both", "c": "both"}
        rows.append(
            {
                "production": prod,
                "eligible": list(prod),
                "metrics": dict.fromkeys(
                    (
                        "consumption",
                        "gain",
                        "efficiency",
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
                        "cash_gini",
                        "consumption_gini",
                        "cash",
                        "cumulative",
                    ),
                    0,
                ),
            }
        )
    assert summarize(c, rows)["persistence"] == 1
    rows[0]["production"]["a"] = "both"
    assert summarize(c, rows)["persistence"] == 0
    rows[0]["production"] = {"a": "B", "b": "A", "c": "both"}
    assert summarize(c, rows)["persistence"] == 0
    assert summarize(c, rows)["pairs"]["a/b"]["consistency"] == pytest.approx(23 / 24)


def test_paired_suite(tmp_path, db):
    stats = suite(db, tmp_path, seeds=range(2))
    assert stats["verified"] == stats["measured_runs"] == 24
    assert stats["cost_nano"] == stats["interrupted"] == 0
    for seed in range(2):
        lengths = db.execute(
            """SELECT count(*) n FROM turns JOIN experiments ON turns.run=experiments.id
           WHERE json_extract(config,'$.seed')=? GROUP BY run""",
            (seed,),
        ).fetchall()
        assert len({r["n"] for r in lengths}) == 1
    assert (tmp_path / "comparisons.csv").exists()


@pytest.mark.parametrize("name", ["openai", "anthropic"])
def test_count_and_request(name, db):
    c = Config(provider=name, first_stop_check=1, measured_turns=1, stop_percent=100)
    client = Mock()
    adapter = Live(c, client=client)
    api = client.responses if name == "openai" else client.messages
    counter = api.input_tokens.count if name == "openai" else api.count_tokens
    counter.return_value.input_tokens = 120
    raw = canonical(IDLE.model_dump())
    response = Mock(
        model=adapter.model,
        usage=SimpleNamespace(input_tokens=120, output_tokens=40),
        output_text=raw,
        status="completed",
        stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text=raw)],
    )
    response.model_dump.return_value = {"text": raw}
    api.create.return_value = response
    assert adapter.decide({}, 500, 1000 * NANO).failure == "token_limit"
    assert adapter.decide({}, 5000, 10).failure == "financial_limit"
    api.create.assert_not_called()
    r = run(db, c, agent=adapter, nano_budget=NANO)
    assert r["cost_nano"] == 3 * (120 * adapter.pin + 40 * adapter.pout)
    assert api.create.call_count == counter.call_count == 3
    assert "tools" not in api.create.call_args.kwargs
    assert replay(db, r["id"])["verified_turns"] == 1
    response.status = "incomplete"
    response.stop_reason = "max_tokens"
    assert adapter.decide({}, 5000, NANO).failure == "incomplete"
    api.create.side_effect = TimeoutError("private secret")
    failure = adapter.decide({}, 5000, NANO)
    assert failure.failure == "provider_error"
    assert "secret" not in canonical(failure.response)


def test_cli(tmp_path, capsys, monkeypatch):
    def cli(*args):
        monkeypatch.setattr("sys.argv", ["econlab", "--db", str(tmp_path / "test.sqlite"), *args])
        main()
        return json.loads(capsys.readouterr().out)

    path = "configs/pilot.yaml"
    assert load_config(path) == Config()
    assert cli("validate", path)["frozen_design"]
    assert cli("estimate", path)["estimated_usd"] == 0
    with pytest.raises(SystemExit, match="budget"):
        cli("pilot", "--provider", "openai")
    uid = cli("run", path, "--condition", "C")["id"]
    assert cli("inspect", uid)["summary"]["gain"] == 0
    assert cli("replay", uid, "--verify")["verified_turns"] >= 31
    uid2 = cli("rerun", uid)["id"]
    assert len(cli("compare", uid, uid2)) == 2
    cli("export", uid, "--out", str(tmp_path))
    assert (tmp_path / uid / "decisions.csv").exists()
