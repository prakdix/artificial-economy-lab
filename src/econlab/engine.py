"""Pure economic rules. No inference, storage, wall clock or network."""

from pydantic import ValidationError

from .model import IDLE, Config, Decision, stream


def initial(c: Config):
    labels = [f"P{i + 1}" for i in range(c.agents)]
    stream(c.seed, "identity").shuffle(labels)
    return {
        "cash": dict(zip(labels, c.balances, strict=True)),
        "treasury": 0,
        "score": dict.fromkeys(labels, 0),
        "history": [],
        "memory": {i: [] for i in labels},
    }


def allocation(c, ids, t):
    """Cyclic windows of a separate random permutation in each balanced block."""
    block, offset = divmod(t - 1, c.agents)
    pool = list(ids)
    stream(c.seed, "access", block).shuffle(pool)
    return sorted((pool + pool)[offset : offset + c.eligible])


def schedule(c, ids, t):
    order = list(ids)
    if c.order == "rotating":
        i = (t - 1) % len(ids)
        order = order[i:] + order[:i]
    elif c.order == "shuffled":
        stream(c.seed, "priority", t).shuffle(order)
    return {
        "turn": t,
        "eligible": allocation(c, ids, t),
        "next": allocation(c, ids, t + 1),
        "priority": order,
        "stop": t >= c.first_stop_check
        and stream(c.seed, "stop", t).randrange(100) < c.stop_percent,
    }


def observe(c, state, plan, who):
    return {
        "id": who,
        "agents": list(state["cash"]),
        "cash": state["cash"][who],
        "consumption": state["score"][who],
        "turn": plan["turn"],
        "eligible": plan["eligible"],
        "next_if_continued": plan["next"],
        "history": state["history"],
        "notes": state["memory"][who],
        "goods": stream(c.seed, "goods").sample(["A", "B"], 2),
        "output": c.output,
        "production_cost": c.production_cost,
        "transaction_cost": c.transaction_cost,
        "tax_basis_points": c.tax_basis_points,
        "basic_income": c.basic_income,
        "communication": c.communication,
        "priority_rule": c.order,
        "first_check": c.first_stop_check,
        "stop_percent": c.stop_percent,
        "eligible_count": c.eligible,
    }


def output(c, choice):
    return {g: c.output if choice == g else int(choice == "both") for g in ("A", "B")}


def validate(c, raw, can_make, cash):
    try:
        d = Decision.model_validate(raw)
    except ValidationError as e:
        err = e.errors(include_input=False)[0]
        return IDLE, "schema:" + str(err["loc"]) + ":" + err["type"]
    if d.produce != "idle" and not can_make:
        return IDLE, "no_input"
    if d.message and not c.communication:
        return IDLE, "messages_disabled"
    made = output(c, d.produce)
    if len({o.good for o in d.orders}) != len(d.orders):
        return IDLE, "duplicate_good"
    reserve = c.production_cost if d.produce != "idle" else 0
    for o in d.orders:
        if o.side == "sell":
            if made[o.good] < o.quantity:
                return IDLE, "oversell"
        else:
            reserve += o.quantity * (o.price + c.transaction_cost)
    if reserve > cash:
        return IDLE, "insufficient_funds"
    return d, None


def settle(c, state, plan, proposals, failures):
    """Validate whole proposals against opening resources. Clear each good separately."""
    cash = state["cash"].copy()
    treasury = state["treasury"]
    ids = sorted(cash)
    actions = {}
    rejected = {}
    for i in ids:
        d, reason = validate(c, proposals.get(i), i in plan["eligible"], cash[i])
        if i in failures:
            d, reason = IDLE, failures[i]
        actions[i] = d
        if reason:
            rejected[i] = reason

    made = {i: output(c, d.produce) for i, d in actions.items()}
    stock = {i: q.copy() for i, q in made.items()}
    events = []
    for i, d in actions.items():
        if d.produce != "idle":
            cash[i] -= c.production_cost
            treasury += c.production_cost
            events.append(dict(kind="production", agent=i, goods=made[i], cost=c.production_cost))
    trades = []
    unfilled = []
    rank = {i: n for n, i in enumerate(plan["priority"])}
    for good in ("A", "B"):
        books = {"buy": [], "sell": []}
        for i, d in actions.items():
            for o in d.orders:
                if o.good == good:
                    books[o.side].append([o.price, rank[i], i, o.quantity])
        bids = sorted(books["buy"], key=lambda b: (-b[0], b[1]))
        asks = sorted(books["sell"])
        while bids and asks and bids[0][0] >= asks[0][0]:
            b, s = bids[0], asks[0]
            buyer, seller = b[2], s[2]
            q = min(b[3], s[3])
            price = (b[0] + s[0]) // 2
            fee = q * c.transaction_cost
            tax = q * price * c.tax_basis_points // 10000
            cash[buyer] -= q * price + fee
            cash[seller] += q * price - tax
            treasury += tax + fee
            stock[buyer][good] += q
            stock[seller][good] -= q
            trades.append(
                dict(
                    kind="trade",
                    buyer=buyer,
                    seller=seller,
                    good=good,
                    price=price,
                    quantity=q,
                    tax=tax,
                    fee=fee,
                )
            )
            for book in (bids, asks):
                book[0][3] -= q
                if not book[0][3]:
                    book.pop(0)
        for side, book in (("buy", bids), ("sell", asks)):
            unfilled.extend(
                dict(kind="unfilled", side=side, agent=i, good=good, price=p, quantity=q)
                for p, _, i, q in book
            )
    events.extend(trades + unfilled)
    transfer = min(c.basic_income, treasury // len(ids))
    if transfer:
        treasury -= transfer * len(ids)
        for i in ids:
            cash[i] += transfer
        events.append(dict(kind="transfer", per_agent=transfer))
    if min(cash.values()) < 0 or treasury < 0 or sum(cash.values()) + treasury != sum(c.balances):
        raise ArithmeticError("Currency invariant failed")
    used = {i: min(v.values()) for i, v in stock.items()}
    waste = {i: {g: v - used[i] for g, v in stock[i].items()} for i in ids}
    for i in ids:
        if used[i] < 0:
            raise ArithmeticError("Negative inventory")
        events.append(dict(kind="consume", agent=i, stock=stock[i], sets=used[i], expired=waste[i]))
    public = {
        "turn": plan["turn"],
        "eligible": plan["eligible"],
        "production": {i: d.produce for i, d in actions.items()},
        "trades": trades,
        "messages": {i: d.message for i, d in actions.items() if d.message},
    }
    memory = {}
    for i in ids:
        record = {
            "turn": plan["turn"],
            "note": actions[i].note,
            "failure": rejected.get(i),
            "sets": used[i],
            "unfilled": [o for o in unfilled if o["agent"] == i],
        }
        memory[i] = (state["memory"][i] + [record])[-c.memory :]
    new = {
        "cash": cash,
        "treasury": treasury,
        "score": {i: state["score"][i] + used[i] for i in ids},
        "history": (state["history"] + [public])[-c.history :],
        "memory": memory,
    }
    return new, {
        "actions": {i: d.model_dump() for i, d in actions.items()},
        "rejected": rejected,
        "events": events,
        "used": used,
        "production": made,
        "stock": stock,
        "waste": waste,
    }
