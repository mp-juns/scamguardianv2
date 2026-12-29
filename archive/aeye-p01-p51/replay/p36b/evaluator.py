"""Audit-only deterministic evaluation on small, synthetic values."""
from collections import Counter
from fractions import Fraction
from itertools import product
from typing import NamedTuple

from contract import (Answer, DIRECTIONS, Invalid, canonical, freeze, parse_rows,
                      public_input, require, validate_gold, validate_manifest,
                      validate_public)


class Count(NamedTuple):
    numerator: int
    denominator: int

    @property
    def rate(self):
        return Fraction(*self) if self.denominator else None


class Side(NamedTuple):
    recall: Fraction
    complete: bool
    exact: bool
    present: bool
    feasible: bool


class ClaimScore(NamedTuple):
    support: Side | None
    refute: Side | None
    state: bool
    complete: bool | None
    exact: bool | None
    joint: bool
    present: bool | None
    feasible: bool | None
    intrusion: frozenset | None
    lost_shared: frozenset
    extra: int
    run: str
    submitted: Answer


class ParentScore(NamedTuple):
    feasible: bool | None
    complete: bool | None
    unique: int
    slots: int
    candidates: int


class Result(NamedTuple):
    status: str
    key: str
    gold_key: str
    claims: dict
    parent: dict
    execution: dict
    excluded: dict
    state: Count
    joint: Count
    complete: Count
    conditional: Count
    parents: Count
    feasible_parents: Count
    intrusion: Count
    intrusion_slots: int | None
    unique: int
    slots: int
    links: tuple
    missing: int
    budget_blocked: int
    candidates: int


def count(values):
    flags = [v for v in values if v is not None]
    return Count(sum(flags),len(flags))


def direction(gold, submitted, pool, cap):
    if not gold:
        return None
    recall = max((Fraction(len(g & p),len(g)) for g in gold for p in submitted),
                 default=Fraction(0))
    available = [g for g in gold if g <= pool]
    return Side(recall, recall == 1, bool(gold & submitted), bool(available),
                any(len(g)<=cap for g in available))


def options(gold, pool):
    # One alternative per required polarity, never a union across alternatives.
    sides = [s for s in (gold.support,gold.refute) if s]
    return {union for pair in product(*sides)
            if (union := frozenset().union(*pair)) <= pool}


def feasible_jointly(choices, limit):
    # Retain distinct reachable unions. Exhaustive only for tiny test fixtures.
    reachable = {frozenset()}
    for alternatives in choices:
        reachable = {a | b for a in reachable for b in alternatives if len(a | b) <= limit}
        if not reachable:
            return False
    return True


def score_claim(g, p, pool, cap, siblings, exhaustive):
    support,refute = sides = [
        direction(getattr(g,s),getattr(p,s),pool,cap) for s in DIRECTIONS]
    required = [s for s in sides if s is not None]
    state = g.state == p.state
    complete = all(s.complete for s in required) if required else None
    exact = all(s.exact for s in required) if required else None
    joint = state and all(getattr(p,s) <= getattr(g,s) for s in DIRECTIONS)
    available = options(g,pool) if required else set()
    feasible = {o for o in available if len(o)<=cap}
    # Only sentences required by every alternative of a required direction
    # can be lost. Keep sibling membership and slot accounting unchanged.
    mandatory = frozenset().union(*(frozenset.intersection(*side)
                                    for side in (g.support,g.refute) if side))
    exclusive = (siblings - g.selected) & pool
    intrusion = p.selected & exclusive if exhaustive and exclusive else None
    return ClaimScore(support,refute,state,complete,exact,joint,
                      bool(available) if required else None,
                      bool(feasible) if required else None,
                      intrusion,(siblings & mandatory)-p.selected,
                      len(p.selected-g.selected),p.run,p),feasible


def evaluate(checked, sealed_gold, submissions):
    m = checked.read()
    gold_key,gold = validate_gold(checked,sealed_gold)
    predictions = parse_rows(m,canonical(submissions),False)
    parents, scores = {}, {}
    groups = {}
    missing = Answer("",run="missing")
    execution,excluded = Counter(),Counter()
    for t in m["claims"]:
        cid = t["cid"]
        groups.setdefault(t["parent"],[]).append(cid)
        execution[predictions.get(cid,missing).run] += 1
        if cid not in gold or gold[cid].state == "unscorable":
            excluded[gold[cid].run if cid in gold else "unannotated"] += 1
    cap = min(m["K"],m["k"])
    for parent, ids in sorted(groups.items()):
        selected = [predictions.get(i,missing).selected for i in ids]
        require(all(len(x)<=m["k"] for x in selected),"claim_budget")
        unique = len(frozenset().union(*selected))
        require(unique<=m["K"],"parent_budget")
        eligible = [i for i in ids if i in gold and gold[i].state!="unscorable"]
        required,choices = [],[]
        for i in eligible:
            siblings = frozenset().union(*(gold[j].selected for j in eligible if j!=i))
            scores[i],possible = score_claim(gold[i],predictions.get(i,missing),
                                            set(m["allowed"][i]),cap,siblings,not excluded)
            if scores[i].complete is not None:
                required.append(scores[i].complete)
                choices.append(possible)
        parents[parent] = ParentScore(
            feasible_jointly(choices,m["K"]) if required else None,
            all(required) if required else None,unique,sum(map(len,selected)),
            len(m["pools"][parent]))

    cs, ps = scores.values(),parents.values()
    exposed = [c.intrusion for c in cs if c.intrusion is not None]
    links = tuple(sum(len(frozenset().union(*getattr(p,s))) for p in predictions.values())
                  for s in DIRECTIONS)
    status = "ok" if scores else ("no_eligible" if groups else "no_data")
    return Result(status,checked.key,gold_key,freeze(scores),freeze(parents),
                  freeze(execution),freeze(excluded),count(c.state for c in cs),
                  count(c.joint for c in cs),count(c.complete for c in cs),
                  count(c.complete for c in cs if c.feasible),count(p.complete for p in ps),
                  count(p.complete for p in ps if p.feasible),count(map(bool,exposed)),
                  None if excluded else sum(map(len,exposed)),
                  sum(p.unique for p in ps),sum(p.slots for p in ps),links,
                  sum(c.present is False for c in cs),
                  sum(c.present and not c.feasible for c in cs if c.present is not None),
                  sum(p.candidates for p in ps))


def compare(left,right):
    """Paired micro differences, left minus right, no method selection."""
    require(isinstance(left,Result) and isinstance(right,Result) and
            left.status == right.status == "ok" and left.key == right.key and
            left.gold_key == right.gold_key and left.claims.keys()==right.claims.keys(),
            "incomparable")
    deltas = {}
    for name in ("state","joint","complete","conditional","parents",
                 "feasible_parents","intrusion"):
        a,b = getattr(left,name),getattr(right,name)
        require(a.denominator==b.denominator,"incomparable")
        deltas[name] = a.rate-b.rate if a.denominator else None
    return freeze(deltas)
