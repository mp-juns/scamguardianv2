"""P36. The immutable auditor ledger is trusted, submissions are not."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from types import MappingProxyType
from urllib.parse import unquote, urlsplit
from ipaddress import IPv6Address
import re
import unicodedata
import json


class Invalid(ValueError):
    """Fail closed. An invalid batch never yields a comparable score."""


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def digest(s):
    return sha256(s.encode("utf8")).hexdigest()


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical(value):
    """All arrays in this schema are unordered. Ranks and offsets are named."""
    if type(value) is dict:
        require(all(type(k) is str for k in value), "schema")
        return {k: canonical(v) for k, v in value.items()}
    if type(value) is list:
        return sorted(map(canonical, value), key=wire)
    require(type(value) in (str, int, bool), "schema")
    return value


def freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({k: freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(map(freeze, value))
    return value


def fields(obj, names, reason="schema"):
    require(type(obj) is dict and set(obj) == set(names.split()), reason)


def string(s):
    return type(s) is str and bool(s.strip())


def strings(seq, reason):
    require(type(seq) is list and all(map(string, seq)) and len(set(seq)) == len(seq), reason)
    return set(seq)


def index(seq, key, reason):
    require(type(seq) is list, reason)
    out = {}
    for row in seq:
        require(type(row) is dict and string(row.get(key)) and row[key] not in out, reason)
        out[row[key]] = row
    return out


def instant(s):
    require(string(s), "time")
    try:
        t = datetime.fromisoformat(s)
        require(t.utcoffset() is not None, "time")
        return t.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise Invalid("time") from None


META = "source doc version content url published available"
SPAN = "start end surface excerpt"


def validate_doc(doc, cutoff):
    fields(doc, META+" verified text")
    require(doc["verified"] is True and
            instant(doc["published"]) <= instant(doc["available"]) <= cutoff, "time")
    require(all(string(doc[k]) for k in ("source","version","text")), "document")
    require(doc["content"] == digest(doc["text"]) and
            doc["doc"] == digest(doc["source"] + ":" + doc["content"]), "document")
    url = doc["url"]
    # Reject raw controls before urlsplit can silently strip them.
    require(string(url) and not any(ch.isspace() or unicodedata.category(ch) == "Cc"
                                    for ch in url), "url")
    require(not re.search(r"%(?![0-9a-fA-F]{2})", url), "url")
    try:
        u = urlsplit(url)
        require(u.scheme in ("http","https") and u.hostname and not u.username
                and u.password is None and u.port != 0, "url")
        if ":" in u.hostname:
            require("%" not in u.hostname, "url")
            IPv6Address(u.hostname)
        else:
            host = unquote(u.hostname, errors="strict").encode("idna").decode("ascii")
            host = host.removesuffix(".")
            require(0 < len(host) <= 253 and all(
                re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
                for label in host.split(".")), "url")
    except ValueError:
        raise Invalid("url") from None


def span(p, text, left, right, reason):
    a, b = p["start"], p["end"]
    require(type(a) is int and type(b) is int and left <= a < b <= right, reason)
    require(text[a:b] == p["surface"] and p["excerpt"] == digest(text[a:b]), reason)
    return a,b


def verify_claim(t, sentences, docs):
    fields(t, "parent cid anchor pointer sid roles proposition", "target")
    require(string(t["parent"]) and string(t["sid"]) and t["sid"] in sentences, "target")
    pointer = sentences[t["sid"]]
    require(wire(t["pointer"]) == wire(pointer), "target")
    text = docs[pointer["doc"]]["text"]
    fields(t["anchor"], SPAN, "offset")
    left,right = span(t["anchor"], text, pointer["start"], pointer["end"], "offset")
    fields(t["roles"], "subject predicate object", "role")
    prop = t["proposition"]
    fields(prop, "subject predicate object polarity condition time scope", "target")
    require(all(map(string,prop.values())) and prop["polarity"] in
            ("affirmed","denied","uncertain"), "target")
    for role, r in t["roles"].items():
        fields(r, SPAN, "role")
        span(r, text, left, right, "role")
        require(r["surface"] == prop[role], "role")


def verify_groups(groups, required, docs):
    """A connected component is monochromatic iff every shared key is."""
    require(type(groups) is list, "group")
    colors, by_parent = {}, {}
    for g in groups:
        fields(g, "parent split publisher origin event near docs contents", "group")
        require(g["split"] in ("train","dev","test") and
                all(string(g[k]) for k in ("parent","publisher","origin","event","near")), "group")
        keys = [(k,g[k]) for k in ("parent","origin","event","near")]
        for name in ("docs","contents"):
            ids = strings(g[name],"group")
            require(ids, "group")
            keys.extend((name,v) for v in sorted(ids))
        for key in keys:
            require(colors.setdefault(key, g["split"]) == g["split"], "leakage")
        require(g["parent"] not in by_parent, "group")
        by_parent[g["parent"]] = g
    for parent, names in required.items():
        require(parent in by_parent, "group")
        g = by_parent[parent]
        require(names <= set(g["docs"]) and
                {docs[d]["content"] for d in names} <= set(g["contents"]), "group")


@dataclass(frozen=True)
class Checked:
    snapshot: str
    key: str

    def read(self):
        return json.loads(self.snapshot)


def validate_manifest(manifest, split_map):
    m, groups = canonical(manifest), canonical(split_map)
    fields(m, "docs sentences claims pools allowed independent cutoff K k condition decomposed")
    require(m["condition"] in ("given","oracle","retrieved") and
            type(m["decomposed"]) is bool, "condition")
    require(all(type(m[k]) is int and m[k] >= 0 for k in ("K","k")), "budget")
    # Group leakage by document; resolve provenance by the exact edition.
    require(type(m["docs"]) is list, "document")
    docs, editions = {}, {}
    cutoff = instant(m["cutoff"])
    for doc in m["docs"]:
        validate_doc(doc, cutoff)
        key = doc["doc"], doc["version"]
        require(key not in editions, "document")
        editions[key] = doc
        docs.setdefault(doc["doc"], doc)  # only immutable text and hash used below
    sentences = index(m["sentences"],"sid","pointer")
    seen = set()
    for p in sentences.values():
        fields(p, META+" sid locator "+SPAN, "pointer")
        require(string(p["doc"]) and p["doc"] in docs and string(p["locator"]), "pointer")
        require(string(p["version"]), "pointer")
        key = p["doc"], p["version"]
        require(key in editions, "pointer")
        doc = editions[key]
        require(all(p[k] == doc[k] for k in META.split()), "pointer")
        a,b = span(p,doc["text"],0,len(doc["text"]),"offset")
        identity = key,a,b
        require(identity not in seen, "pointer")
        seen.add(identity)
    claims = index(m["claims"],"cid","target")
    for t in claims.values():
        verify_claim(t,sentences,docs)
    for name in ("allowed","independent"):
        require(type(m[name]) is dict and m[name].keys() == claims.keys(), "schema")
    require(type(m["pools"]) is dict, "pool")
    required = {}
    for parent,pool in m["pools"].items():
        require(type(pool) is dict and pool.keys() <= sentences.keys() and
                all(type(r) is int and r>=0 for r in pool.values()) and
                len(set(pool.values())) == len(pool), "pool")
        required[parent] = {sentences[e]["doc"] for e in pool}
    for cid,t in claims.items():
        parent = t["parent"]
        require(parent in required,"pool")
        own = t["pointer"]
        allowed = strings(m["allowed"][cid],"pool")
        independent = strings(m["independent"][cid],"independence")
        require(allowed <= m["pools"][parent].keys(), "pool")
        require(allowed <= independent <= sentences.keys() and
                all(sentences[s]["source"] != own["source"] for s in independent),
                "independence")
        required[parent].add(own["doc"])
        required[parent].update(sentences[e]["doc"] for e in independent)
    verify_groups(groups,required,docs)
    snapshot = wire(m)
    return Checked(snapshot, digest(wire(["P36b.contract.1",m,groups])))


def public_input(checked):
    """Whitelist only supplied text, allowed evidence and fixed ranks."""
    m = checked.read()
    sentences = {s["sid"]:s for s in m["sentences"]}
    return freeze({t["cid"]:dict(text=t["anchor"]["surface"],
                   candidates=[dict(sid=s,surface=sentences[s]["surface"],
                                    rank=m["pools"][t["parent"]][s])
                               for s in m["allowed"][t["cid"]]])
                   for t in m["claims"]})


def validate_public(view, checked):
    require(view == public_input(checked), "private")


DIRECTIONS = ("support","refute")


@dataclass(frozen=True)
class Answer:
    state: str
    support: frozenset = frozenset()
    refute: frozenset = frozenset()
    run: str = "complete"

    @property
    def selected(self):
        return frozenset().union(*self.support,*self.refute)


def parse_rows(m, rows, gold):
    require(type(rows) is list, "rows")
    targets = {t["cid"]:t for t in m["claims"]}
    registry = {p["sid"]:wire(p) for p in m["sentences"]}
    out = {}
    for r in rows:
        require(type(r) is dict and type(r.get("target")) is dict, "target")
        cid = r["target"].get("cid")
        require(string(cid) and cid in targets and wire(r["target"]) == wire(targets[cid]),
                "target")
        require(cid not in out,"duplicate_claim")
        if gold and "exclude" in r:
            fields(r,"target exclude")
            require(r["exclude"] in ("partial","uncertain","unannotated"),"exclude")
            out[cid] = Answer("unscorable",run=r["exclude"])
            continue
        if not gold and r.get("run") in ("not_run","error"):
            fields(r,"target run")
            out[cid] = Answer("",run=r["run"])
            continue
        fields(r,"target state support refute" + ("" if gold else " run"))
        require(gold or r["run"]=="complete","run")
        sides = []
        for side in DIRECTIONS:
            bundles = set()
            require(type(r[side]) is list,"bundle")
            for bundle in r[side]:
                require(type(bundle) is list and bundle,"empty_bundle")
                names = set()
                for p in bundle:
                    require(type(p) is dict and string(p.get("sid")),"pointer")
                    sid = p["sid"]
                    require(registry.get(sid)==wire(p), "pointer")
                    require(sid in m["independent"][cid],"independence")
                    require(gold or sid in m["allowed"][cid],"outside_pool")
                    require(sid not in names,"duplicate_pointer")
                    names.add(sid)
                item = frozenset(names)
                require(item not in bundles,"duplicate_bundle")
                bundles.add(item)
            sides.append(frozenset(bundles))
        pos, neg = sides
        require(not pos & neg,"opposed_copy")
        expected = ("insufficient","support","refute","conflict")[bool(pos)+2*bool(neg)]
        require(r["state"] == expected,"state")
        out[cid] = Answer(expected,pos,neg)
    return freeze(out)


def validate_gold(checked, sealed_gold):
    g = canonical(sealed_gold)
    fields(g,"revision rows","gold")
    require(string(g["revision"]),"gold")
    return digest(wire(g)),parse_rows(checked.read(),g["rows"],True)
