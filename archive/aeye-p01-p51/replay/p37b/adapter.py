"""P37a synthetic contract. No IO, retrieval, model, or real-data entry point."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from itertools import groupby
import json
import re
from types import MappingProxyType
from typing import NamedTuple

K, k = 5, 3
RELATION = {"NOT ENOUGH INFO": "related-but-not-sufficient",
            "SUPPORTS": "benchmark-supports", "REFUTES": "benchmark-refutes"}
STRUCTURE = re.compile(r"(?:header_cell|cell)_\d+_\d+_\d+|table_caption_\d+|item_\d+_\d+")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def nonempty(x):
    return type(x) is str and bool(x.strip())


@dataclass(frozen=True)
class Pointer:
    snapshot: str
    page: str
    page_hash: str
    sid: str
    field: str
    position: int
    text: str
    # No page revision, publication or availability metadata manufactured.
    revision: str | None = None
    published: str | None = None
    available: str | None = None

    @property
    def span(self):
        return (0,len(self.text))  # field-local Unicode offsets only

    @property
    def text_hash(self):
        return digest(self.text)


@dataclass(frozen=True)
class Pair:
    cid: int
    text: str
    page: str
    pool: tuple
    gold: frozenset
    weight: Fraction
    batch_id: str
    split: str

    @property
    def observed(self):
        return frozenset().union(*self.gold)

    @property
    def within_budget(self):
        return any(len(g) <= min(K,k) for g in self.gold)

    def features(self):
        return tuple(dict(claim=self.text,sentence=p.text,position=p.position)
                     for p in self.pool)


@dataclass(frozen=True)
class Claim:
    key: tuple
    raw_json: str
    relation: str
    pairs: tuple
    reason: str | None
    alternative_kinds: tuple

    @property
    def raw(self):
        return json.loads(self.raw_json)


class Counts(NamedTuple):
    claims: int
    sets: int
    sentence_sets: int
    sentence_claims: int
    pairs: int


class Batch(NamedTuple):
    header: dict
    claims: tuple
    counts: Counts


def registry(pages, snapshot):
    pools, refs = {}, {}
    for page in pages:
        require(type(page) is dict and nonempty(page.get("title")), "page")
        name, order = page["title"], page.get("order")
        require(name not in pools and type(order) is list and all(map(nonempty,order))
                and len(order)==len(set(order)), "page order")
        page_hash = digest(wire(page))
        pool = []
        for i,field in enumerate(order):
            require(field in page, "missing field")
            if not re.fullmatch(r"sentence_\d+",field):
                require(re.fullmatch(r"(section|table|list)_\d+",field), "element type")
                continue
            sid = name+"_"+field
            require(sid not in refs and nonempty(page[field]), "sentence")
            refs[sid] = name
            pool.append(Pointer(snapshot,name,page_hash,sid,field,i,page[field]))
        pools[name] = tuple(pool)
    return pools,refs


def alternative(group, pools, refs):
    require(type(group) is dict and set(group)=={"content","context"}, "evidence set")
    content, context = group["content"], group["context"]
    require(type(content) is list and content and all(map(nonempty,content))
            and len(set(content))==len(content), "content")
    require(type(context) is dict and context.keys() <= set(content)
            and all(type(v) is list and all(map(nonempty,v)) for v in context.values()),
            "context")
    # Structural references are classified by type, never resolved to text.
    sentences = [x for x in content if x in refs]
    for x in set(content)-set(sentences):
        matches = [p for p in pools if x.startswith(p+"_") and
                   STRUCTURE.fullmatch(x[len(p)+1:])]
        require(len(matches)==1, "unresolved element")
    if not sentences:
        return "structured",None
    if len(sentences)!=len(content):
        return "mixed",None
    pages = {refs[x] for x in sentences}
    if len(pages)!=1:
        return "multi_page",None
    return "sentence",next(iter(pages))


def adapt(rows, pages, *, snapshot, split):
    """Synthetic v1 envelope. Reject malformed input rather than skip lines."""
    require(nonempty(snapshot) and nonempty(split), "identity")
    require(type(rows) is list and rows and type(rows[0]) is dict
            and set(rows[0])=={"header"}, "missing header")
    header = json.loads(wire(rows[0]["header"]))
    require(type(header) is dict and header.get("version")=="v1", "synthetic v1 header")
    release = digest(wire(rows))
    pools,refs = registry(pages,snapshot)
    seen,claims = set(),[]
    nsets = sentence_sets = sentence_claims = pairs = 0
    for row in rows[1:]:
        require(type(row) is dict and type(row.get("id")) is int
                and row["id"] not in seen and nonempty(row.get("claim")), "claim")
        cid = row["id"]
        seen.add(cid)
        require(nonempty(row.get("label")) and row["label"] in RELATION, "label")
        sets = row.get("evidence")
        require(type(sets) is list and len(sets)<=3, "evidence")
        by_page = defaultdict(set)
        kinds = []
        for group in sets:
            kind,page = alternative(group,pools,refs)
            kinds.append(kind)
            if page is not None:
                by_page[page].add(frozenset(group["content"]))
        nsets += len(sets)
        pure = sum(kind in ("sentence","multi_page") for kind in kinds)
        sentence_sets += pure
        sentence_claims += int(pure>0)
        # Never choose a representative page or a fragment of a mixed set.
        views = tuple(Pair(cid,row["claim"],page,pools[page],frozenset(by_page[page]),
                           Fraction(1,len(by_page)),release,split) for page in sorted(by_page))
        pairs += len(views)
        reason = None
        if not views:
            reason = ("empty" if not sets else "multi_page" if pure else
                      "mixed" if "mixed" in kinds else "structured")
        claims.append(Claim((release,split,cid),wire(row),RELATION[row["label"]],
                            views,reason,tuple(kinds)))
    return Batch(header,tuple(claims),Counts(len(claims),nsets,sentence_sets,
                                            sentence_claims,pairs))


def claim_mean(batch, values):
    """Aggregate supplied toy indicators, one total unit per eligible claim."""
    expected = {(p.cid,p.page):p.weight for c in batch.claims for p in c.pairs}
    require(expected.keys()==values.keys(),"incomplete sample")
    if not expected:
        return None
    return sum(w*values[key] for key,w in expected.items()) / sum(expected.values())


def selected(pair, ids):
    items = frozenset(ids)
    require(len(items)==len(ids) and len(items)<=k and
            items <= {p.sid for p in pair.pool},"selection")
    return items


def recovery(pair, ids):
    items = selected(pair,ids)
    partial = max(Fraction(len(items & g),len(g)) for g in pair.gold)
    return partial==1,partial


class Allocation(NamedTuple):
    chosen: object
    unique: int
    slots: int


def same_page(pairs, mapping):
    require(pairs and len({p.cid for p in pairs})==len(pairs)
            and {p.cid for p in pairs}==mapping.keys(),"claim roster")
    pool = pairs[0].pool
    require(all(p.pool==pool and p.page==pairs[0].page for p in pairs),"candidate pool")
    require(all(p.batch_id==pairs[0].batch_id and p.split==pairs[0].split
                for p in pairs), "mixed batch or split")
    return {p.sid:p.position for p in pool}


def allocate(pairs, rankings):
    """Apply budget to supplied permutations only. No access to annotations."""
    position = same_page(pairs,rankings)
    for order in rankings.values():
        require(type(order) in (list,tuple), "ordered ranking required")
        require(len(order)==len(position) and set(order)==position.keys(),"full ranking")
    ordered = sorted(pairs,key=lambda p:(digest("37:"+p.text),p.text))
    groups = [tuple(p.cid for p in group) for _,group in groupby(ordered,key=lambda p:p.text)]
    chosen = {p.cid:[] for p in pairs}
    used = set()
    for _ in range(k):
        for group in groups:
            # Simultaneous requests. Admit at most the remaining distinct ids.
            requests = {cid:next((s for s in rankings[cid] if s not in chosen[cid]),None)
                        for cid in group}
            fresh = set(requests.values()) - used - {None}
            used.update(sorted(fresh,key=position.get)[:K-len(used)])
            for cid in group:
                best = next((s for s in rankings[cid] if s in used and s not in chosen[cid]),None)
                if best is not None:
                    chosen[cid].append(best)
    return Allocation(MappingProxyType({i:tuple(chosen[i]) for i in sorted(chosen)}),
                      len(used),sum(map(len,chosen.values())))


class ObservedLinks(NamedTuple):
    observed_sibling_only: frozenset
    observed_required_shared_loss: frozenset


def observed_links(pairs, chosen):
    """Only observed within-page annotations, never assumed exhaustive."""
    same_page(pairs,chosen)
    links = {p.cid:selected(p,chosen[p.cid]) for p in pairs}
    require(len(set().union(*links.values()))<=K,"page budget")
    sibling_only, lost = set(),set()
    for p in pairs:
        others = set().union(*(q.observed for q in pairs if q.cid!=p.cid))
        mandatory = frozenset.intersection(*p.gold)
        sibling_only.update((p.cid,s) for s in (links[p.cid] & others)-p.observed)
        lost.update((p.cid,s) for s in (mandatory & others)-links[p.cid])
    return ObservedLinks(frozenset(sibling_only),frozenset(lost))
