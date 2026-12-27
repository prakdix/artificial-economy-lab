"""SQLite journal. One completed turn per transaction. Views expose the nested records."""

import hashlib
import json
import sqlite3
import sys
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from . import __version__
from .engine import initial, observe, settle
from .metrics import measure, summarize
from .model import Config, canonical, checksum

SCHEMA = """
CREATE TABLE IF NOT EXISTS experiments (
 id TEXT PRIMARY KEY, suite TEXT, started TEXT, protocol TEXT, engine TEXT, source_hash TEXT,
 python TEXT, config TEXT, model TEXT, instructions TEXT, status TEXT, reason TEXT, summary TEXT);
CREATE TABLE IF NOT EXISTS agents (
 run TEXT REFERENCES experiments(id), agent TEXT, currency INTEGER, token_limit INTEGER,
 PRIMARY KEY(run,agent));
CREATE TABLE IF NOT EXISTS turns (
 run TEXT REFERENCES experiments(id), turn INTEGER, plan TEXT, outcome TEXT, metrics TEXT,
 PRIMARY KEY(run, turn));
CREATE TABLE IF NOT EXISTS snapshots (
 run TEXT REFERENCES experiments(id), turn INTEGER, state TEXT, checksum TEXT, PRIMARY KEY(run,turn));
CREATE TABLE IF NOT EXISTS decisions (
 run TEXT REFERENCES experiments(id), turn INTEGER, agent TEXT, observation TEXT, response TEXT,
 proposal TEXT, executed TEXT, reason TEXT, failure TEXT, model TEXT,
 input_tokens INTEGER, output_tokens INTEGER, cost_nano INTEGER, latency_ms REAL,
 PRIMARY KEY(run,turn,agent));
CREATE VIEW IF NOT EXISTS events AS
 SELECT t.run,t.turn,e.key AS seq,json_extract(e.value,'$.kind') AS kind,e.value AS payload
 FROM turns t,json_each(t.outcome,'$.events') e;
CREATE VIEW IF NOT EXISTS transactions AS SELECT * FROM events WHERE kind='trade';
CREATE VIEW IF NOT EXISTS metrics AS SELECT run,turn,metrics AS payload FROM turns;
CREATE VIEW IF NOT EXISTS memory AS SELECT run,turn,agent,json_extract(executed,'$.note') AS note
 FROM decisions WHERE executed IS NOT NULL;
CREATE VIEW IF NOT EXISTS inference_usage AS
 SELECT run,turn,agent,model,input_tokens,output_tokens,cost_nano,latency_ms FROM decisions;
CREATE VIEW IF NOT EXISTS prompts AS
 SELECT d.run,d.turn,d.agent,x.instructions,d.observation
 FROM decisions d JOIN experiments x ON x.id=d.run;
"""


@contextmanager
def database(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SCHEMA)
        yield db
    finally:
        db.close()


def source_hash():
    paths = sorted(Path(__file__).parent.glob("*.py"))
    return hashlib.sha256(b"".join(p.name.encode() + p.read_bytes() for p in paths)).hexdigest()


def start(db, c, agent, suite):
    uid = uuid.uuid4().hex
    state = initial(c)
    budgets = c.budgets(state["cash"])
    with db:
        db.execute(
            "INSERT INTO experiments VALUES (?,?,?,?,?,?,?,?,?,?,?,NULL,NULL)",
            (
                uid,
                suite,
                datetime.now(UTC).isoformat(),
                c.protocol,
                __version__,
                source_hash(),
                sys.version,
                canonical(c.model_dump()),
                agent.model,
                agent.instructions,
                "running",
            ),
        )
        db.executemany(
            "INSERT INTO agents VALUES (?,?,?,?)",
            [(uid, i, value, budgets[i]) for i, value in state["cash"].items()],
        )
        snapshot(db, uid, 0, state)
    return uid, state


def snapshot(db, uid, t, state):
    db.execute(
        "INSERT INTO snapshots VALUES (?,?,?,?)", (uid, t, canonical(state), checksum(state))
    )


def save(db, uid, plan, state, outcome, metrics, records):
    t = plan["turn"]
    with db:
        for i, (obs, response, ms) in records.items():
            db.execute(
                "INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    uid,
                    t,
                    i,
                    canonical(obs),
                    canonical(response.response),
                    canonical(response.proposal),
                    canonical(outcome["actions"][i]) if outcome else None,
                    outcome["rejected"].get(i) if outcome else "turn_interrupted",
                    response.failure,
                    response.model,
                    response.input_tokens,
                    response.output_tokens,
                    response.cost_nano,
                    ms,
                ),
            )
        if outcome:
            db.execute(
                "INSERT INTO turns VALUES (?,?,?,?,?)",
                (uid, t, canonical(plan), canonical(outcome), canonical(metrics)),
            )
            snapshot(db, uid, t, state)


def get(db, uid):
    row = db.execute("SELECT * FROM experiments WHERE id=?", (uid,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown run {uid}")
    return row


def step(state, plan, metrics):
    return {
        "production": state["history"][-1]["production"],
        "eligible": plan["eligible"],
        "metrics": metrics,
    }


def replay(db, uid):
    """Use stored schedules and proposals, never model calls or random sampling for settlement."""
    row = get(db, uid)
    if row["engine"] != __version__:
        raise ValueError("Replay requires the recorded engine version")
    c = Config.model_validate_json(row["config"])
    state = initial(c)

    def check(t, state):
        snap = db.execute("SELECT * FROM snapshots WHERE run=? AND turn=?", (uid, t)).fetchone()
        if not snap or snap["checksum"] != checksum(state) or snap["state"] != canonical(state):
            raise ValueError(f"State mismatch on turn {t}")

    check(0, state)
    rows = []
    stopped = False
    for entry in db.execute("SELECT * FROM turns WHERE run=? ORDER BY turn", (uid,)):
        plan = json.loads(entry["plan"])
        t = len(rows) + 1
        if stopped or t != entry["turn"] or plan["turn"] != t:
            raise ValueError(f"Invalid turn sequence at {t}")
        decisions = {
            d["agent"]: d
            for d in db.execute("SELECT * FROM decisions WHERE run=? AND turn=?", (uid, t))
        }
        if decisions.keys() != state["cash"].keys():
            raise ValueError(f"Missing decision at {t}")
        for i, d in decisions.items():
            if d["observation"] != canonical(observe(c, state, plan, i)):
                raise ValueError(f"Observation mismatch at {t}")
        proposals = {i: json.loads(d["proposal"]) for i, d in decisions.items()}
        failures = {i: d["failure"] for i, d in decisions.items() if d["failure"]}
        state, outcome = settle(c, state, plan, proposals, failures)
        metrics = measure(c, state, plan, outcome)
        if (
            canonical(outcome) != entry["outcome"]
            or canonical(metrics) != entry["metrics"]
            or any(
                d["executed"] != canonical(outcome["actions"][i])
                or d["reason"] != outcome["rejected"].get(i)
                for i, d in decisions.items()
            )
        ):
            raise ValueError(f"Settlement mismatch at {t}")
        check(t, state)
        rows.append(step(state, plan, metrics))
        stopped = plan["stop"]
    if row["status"] == "complete" and not stopped:
        raise ValueError("Missing terminal turn")
    if row["summary"] and canonical(summarize(c, rows)) != row["summary"]:
        raise ValueError("Summary mismatch")
    return {
        "id": uid,
        "verified_turns": len(rows),
        "checksum": checksum(state),
        "status": row["status"],
    }
