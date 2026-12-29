"""P36 01–32. All data here are invented in memory."""
import unittest
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
from fractions import Fraction

try:
    import evaluator as api
except ModuleNotFoundError as exc:
    if exc.name != "evaluator":
        raise
    api = None


def digest(text):
    return sha256(text.encode()).hexdigest()


NOW = "2020-03-01T00:00:00+00:00"
EARLY = "2020-01-01T00:00:00+00:00"


def document(source, text):
    content = digest(text)
    return dict(source=source, content=content, doc=digest(source + ":" + content),
                url="https://" + source + ".invalid/story", version="v1",
                published=EARLY, available=NOW, verified=True, text=text)


def span(text, start, end):
    return dict(start=start, end=end, surface=text[start:end],
                excerpt=digest(text[start:end]))


def sentence(doc, name, start, end):
    return dict(**{k: v for k, v in doc.items() if k not in ("text", "verified")},
                sid=name, locator="para/" + name, **span(doc["text"], start, end))


def split(parent, part, docs):
    return dict(parent=parent, split=part, publisher="media", origin="origin"+parent,
                event="event"+parent, near="near"+parent, docs=[d["doc"] for d in docs],
                contents=[d["content"] for d in docs])


def fixture(gold=("a",), pred=None, K=5, k=5, pool="abcdx"):
    # a and b are deliberately identical text at different Unicode positions.
    source = document("source", "가나다라마바사아자")
    ext = document("external", "한🙂증거증거다라바")
    ev = {name: sentence(ext, name, i, j) for name, i, j in
          (("a", 2, 4), ("b", 4, 6), ("c", 6, 7), ("d", 7, 8), ("x", 8, 9))}
    docs = [source, ext]
    targets = []
    for i in range(len(gold)):
        start = i * 3
        cid = "ABC"[i]
        text = source["text"]
        roles = {r: span(text, start+j, start+j+1)
                 for j, r in enumerate(("subject", "predicate", "object"))}
        targets.append(dict(cid=cid, parent="P", sid="q", roles=roles,
                            anchor=span(text, start, start+3), pointer=sentence(source, "q", 0, 9),
                            proposition=dict(subject=text[start], predicate=text[start+1],
                                             object=text[start+2], polarity="affirmed",
                                             condition="if", time="then", scope="local")))
    m = dict(docs=docs, sentences=[sentence(source, "q", 0, 9), *ev.values()],
             claims=targets, pools={"P": {c: i for i, c in enumerate("abcdx") if c in pool}},
             allowed={t["cid"]: list(pool) for t in targets},
             independent={t["cid"]: list(ev) for t in targets}, cutoff=NOW, K=K, k=k,
             condition="given", decomposed=False)
    groups = [split("P", "test", docs)]

    def record(t, spec):
        pos, _, neg = spec.partition("-")
        def bundles(s):
            return [[deepcopy(ev[c]) for c in b] for b in s.split("|")] if s else []
        label = ("insufficient", "support", "refute", "conflict")[bool(pos)+2*bool(neg)]
        return dict(target=deepcopy(t), state=label, support=bundles(pos), refute=bundles(neg))

    sealed = dict(revision="g1", rows=[record(t, s) for t, s in zip(targets, gold)])
    submissions = [dict(run="complete", **record(t, s))
                   for t, s in zip(targets, gold if pred is None else pred)]
    return m, groups, sealed, submissions


class Contract(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(api, "P36 evaluator not implemented")

    def check(self, data):
        before = deepcopy(data)
        m, groups, g, p = data
        result = api.evaluate(api.validate_manifest(m, groups), g, p)
        self.assertEqual(data, before)
        self.assertEqual(result, api.evaluate(api.validate_manifest(m, groups), g, p))
        return result

    def score(self, *args, **kw):
        return self.check(fixture(*args, **kw))

    def bad(self, data, reason):
        with self.assertRaisesRegex(api.Invalid, "^"+reason+"$"):
            self.check(data)

    def test_01_share(self):
        r = self.score(["a", "a"], K=1, k=1)
        self.assertEqual((r.joint, r.parents, r.unique, r.slots, r.intrusion),
                         ((2,2), (1,1), 1, 2, (0,0)))
        self.assertIsNone(r.intrusion.rate)

    def test_02_opposite(self):
        r = self.score(["a", "-a"])
        self.assertEqual((r.joint, r.links, r.unique), ((2,2), (1,1), 1))

    def test_03_swap(self):
        r = self.score(["a","b"], ["b","a"])
        self.assertEqual((r.state,r.joint,r.intrusion,r.parents),
                         ((2,2),(0,2),(2,2),(0,1)))

    def test_04_alternative(self):
        c = self.score(["ab|cd"], ["cd"]).claims["A"]
        self.assertEqual((c.support.recall,c.complete,c.exact,c.joint), (1,True,True,True))

    def test_05_mix(self):
        c = self.score(["ab|cd"], ["ad"]).claims["A"]
        self.assertEqual((c.support.recall,c.complete,c.exact,c.joint), (.5,False,False,False))

    def test_06_fragments(self):
        c = self.score(["ab|cd"], ["a|b"]).claims["A"]
        self.assertEqual((c.support.recall,c.complete), (.5,False))

    def test_07_extra(self):
        c = self.score(["ab"], ["abx"]).claims["A"]
        self.assertEqual((c.complete,c.exact,c.joint,c.extra), (True,False,False,1))

    def test_08_direction(self):
        c = self.score(["-a"], ["a"]).claims["A"]
        self.assertEqual((c.refute.recall,c.state,c.joint), (0,False,False))

    def test_09_conflict(self):
        self.assertEqual(self.score(["ab-c"]).joint, (1,1))
        c = self.score(["ab-c"], ["ab"]).claims["A"]
        self.assertEqual((c.support.recall,c.refute.recall,c.complete,c.state,c.joint),
                         (1,0,False,False,False))

    def test_10_insufficient(self):
        r = self.score([""], pool="")
        self.assertEqual((r.state,r.joint,r.complete,r.parents), ((1,1),(1,1),(0,0),(0,0)))
        self.assertIsNone(r.complete.rate)
        self.assertIsNone(r.parents.rate)

    def test_11_missing(self):
        r = self.score(["a"], [""], pool="")
        self.assertEqual((r.missing,r.state,r.joint,r.complete), (1,(0,1),(0,1),(0,1)))

    def test_12_composition(self):
        r = self.score(["a","b",""], ["a","b","ab"])
        self.assertFalse(r.claims["C"].joint)
        self.assertEqual(r.joint,(2,3))

    def test_13_unallowed(self):
        c = self.score(["a|b"], ["a|x"]).claims["A"]
        self.assertTrue(c.exact)
        self.assertFalse(c.joint)

    def test_14_cap(self):
        r = self.score(["ab"], ["a"], k=1)
        c = r.claims["A"]
        self.assertEqual((c.present,c.feasible,c.support.recall,r.complete,r.conditional),
                         (True,False,Fraction(1,2),(0,1),(0,0)))

    def test_15_parent_cap(self):
        r = self.score(["a","b"], ["a",""], K=1,k=1)
        self.assertTrue(all(c.feasible for c in r.claims.values()))
        self.assertFalse(r.parent["P"].feasible)
        self.bad(fixture(["a","b"], K=1,k=1), "parent_budget")

    def test_16_global_alternative(self):
        r = self.score(["a|c","b|c"], ["c","c"], K=1,k=1)
        self.assertTrue(r.parent["P"].feasible)
        self.assertEqual(r.parents,(1,1))

    def test_17_invalid_selection(self):
        for spec, why in [("x","outside_pool"),("ab","claim_budget"),
                          ("a|a","duplicate_bundle"),("aa","duplicate_pointer")]:
            with self.subTest(spec=spec):
                self.bad(fixture(["a"], [spec], pool="ab",k=1), why)

    def test_18_order(self):
        d = fixture(["ab|cd","a"], ["cd|ab","a"])
        old = self.check(d)
        for path in [(0,"docs"), (0,"sentences"), (0,"claims"), (0,"allowed","A"),
                     (2,"rows"), (2,"rows",0,"support"), (2,"rows",0,"support",0),
                     (3,), (3,0,"support"), (3,0,"support",0)]:
            with self.subTest(path=path):
                clone = deepcopy(d)
                x = clone
                for f in path:
                    x = x[f]
                x.reverse()
                self.assertEqual(old, self.check(clone))
        with self.assertRaises(TypeError):
            old.claims["A"] = None

    def test_19_identity(self):
        base = self.score()
        for key, value in [("K",4),("k",4),("cutoff","2021-01-01T00:00:00Z"),
                           ("rank",8),("gold","g2"),("pool","abcd")]:
            with self.subTest(key=key):
                d = fixture(pool=value if key=="pool" else "abcdx")
                if key=="rank":
                    d[0]["pools"]["P"]["a"] = value
                elif key=="gold":
                    d[2]["revision"] = value
                elif key!="pool":
                    d[0][key] = value
                with self.assertRaisesRegex(api.Invalid,"incomparable"):
                    api.compare(base, self.check(d))

    def test_20_oracle(self):
        results = []
        for mode, dec in [("given",False),("oracle",False),("retrieved",False),("given",True)]:
            d = fixture()
            d[0].update(condition=mode,decomposed=dec)
            results.append(self.check(d))
        for left,right in combinations(results,2):
            with self.assertRaisesRegex(api.Invalid,"incomparable"):
                api.compare(left,right)

    def test_21_pointers(self):
        for claim in (True,False):
            for field in ("source","doc","version","published","available","sid",
                          "locator","content","excerpt","url"):
                with self.subTest(claim=claim,field=field):
                    d = fixture()
                    row = d[3][0]
                    p = row["target"]["pointer"] if claim else row["support"][0][0]
                    p[field] = "changed"
                    self.bad(d, "target" if claim else "pointer")

    def test_22_unicode(self):
        self.assertEqual(self.score(["ab"]).unique,2)
        for bounds in [(4,6),(len("한🙂".encode()),9),(True,4),(-1,4),(2,2),(2,10),(2,3)]:
            with self.subTest(bounds=bounds):
                d = fixture()
                d[3][0]["support"][0][0].update(start=bounds[0],end=bounds[1])
                self.bad(d,"pointer")
        d = fixture()
        d[0]["sentences"][1]["start"] = True
        self.bad(d,"offset")

    def test_23_binding(self):
        for key in ("condition","polarity","time","scope","subject","object","cid"):
            with self.subTest(key=key):
                d = fixture(["a","b"])
                t = d[3][0]["target"]
                (t if key=="cid" else t["proposition"])[key] = "B"
                self.bad(d,"target")
        for missing in (True,False):
            d = fixture()
            roles = d[0]["claims"][0]["roles"]
            if missing:
                del roles["subject"]
            else:
                roles["subject"] = span(d[0]["docs"][0]["text"],3,4)
            self.bad(d,"role")

    def test_24_provenance(self):
        for i in (0,1):
            for key,value,err in [("available","2020-01-02","time"),("verified",False,"time"),
                                  ("available","2021-01-01T00:00:00Z","time"),
                                  ("url","not a URL","url")]:
                with self.subTest(i=i,key=key,value=value):
                    d = fixture()
                    d[0]["docs"][i][key] = value
                    self.bad(d,err)
        d = fixture()
        d[0]["independent"]["A"].remove("a")
        self.bad(d,"independence")
        d = fixture()
        d[0]["pools"]["P"]["q"] = 8
        d[0]["allowed"]["A"].append("q")
        d[0]["independent"]["A"].append("q")
        self.bad(d,"independence")
        self.assertEqual(self.score().joint,(1,1))

    def test_25_empty(self):
        self.assertEqual(self.score([]).status,"no_data")
        for reason in ("uncertain","partial","unannotated"):
            d = fixture()
            if reason=="unannotated":
                d[2]["rows"].clear()
            else:
                row = d[2]["rows"][0]
                row.clear()
                row.update(target=d[0]["claims"][0],exclude=reason)
            r = self.check(d)
            self.assertEqual((r.excluded[reason],r.status,r.joint.rate,r.intrusion.rate),
                             (1,"no_eligible",None,None))

    def test_26_execution(self):
        for why in ("not_run","error","missing"):
            r = fixture([""])
            row = r[3].pop()
            if why!="missing":
                r[3].append(dict(run=why,target=row["target"]))
            result = self.check(r)
            self.assertEqual((result.execution[why],result.joint,result.state),(1,(0,1),(0,1)))

    def test_27_malformed(self):
        for case, reason in [("unknown","target"),("duplicate","duplicate_claim"),
                             ("state","state"),("empty","empty_bundle"),
                             ("wrong","state"),("copy","opposed_copy")]:
            with self.subTest(case=case):
                d = fixture()
                p = d[3][0]
                if case=="unknown":
                    p["target"]["cid"]="not-registered"
                elif case=="duplicate":
                    d[3].append(deepcopy(p))
                elif case=="empty":
                    d[2]["rows"][0]["support"]=[[]]
                elif case=="copy":
                    p.update(state="conflict",refute=deepcopy(p["support"]))
                else:
                    p["state"]="invented" if case=="state" else "refute"
                self.bad(d,reason)

    def test_28_leakage(self):
        for field in ("parent","origin","docs","contents","event","near","indirect"):
            with self.subTest(field=field):
                d = fixture()
                groups = d[1]
                other = split("T","train",[document("other","z")])
                if field=="indirect":
                    bridge = split("Q","test",[document("bridge","y")])
                    bridge["near"]=groups[0]["near"]
                    other["event"]=bridge["event"]
                    groups.append(bridge)
                else:
                    other[field]=deepcopy(groups[0][field])
                    if field=="docs":
                        other[field]=other[field][1:]
                groups.append(other)
                self.bad(d,"leakage")

    def test_29_groups(self):
        d = fixture()
        d[1].append(split("T","train",[document("source","different")]))
        self.assertEqual(self.check(d).joint,(1,1))
        del d[1][1]["event"]
        self.bad(d,"group")

    def test_30_tradeoff(self):
        a = self.score(["ab","ac"], ["abc","abc"])
        b = self.score(["ab","ac"], ["ab","c"])
        self.assertEqual((a.intrusion,a.complete,a.parents),((2,2),(2,2),(1,1)))
        self.assertEqual((b.intrusion,b.complete,b.parents),((0,2),(1,2),(0,1)))
        self.assertEqual(b.claims["B"].lost_shared, frozenset("a"))
        self.assertEqual(api.compare(b,a)["complete"], Fraction(-1,2))

    def test_31_joint_budget(self):
        c = self.score(["ab-c"],["ab"],pool="abc",K=2,k=2).claims["A"]
        self.assertEqual((c.support.feasible,c.refute.feasible,c.feasible,c.refute.recall),
                         (True,True,False,0))

    def test_32_separation(self):
        d = fixture()
        checked = api.validate_manifest(*d[:2])
        view = api.public_input(checked)
        for key in ("state","alternative_id","sibling_gold","split","roles"):
            with self.subTest(key=key):
                self.assertNotIn(key,view)
                with self.assertRaisesRegex(api.Invalid,"private"):
                    api.validate_public(dict(view, **{key:"hidden"}),checked)
        old = self.check(d)
        d[2]["rows"][0]["support"] = [[d[0]["sentences"][2]]]
        new = self.check(d)
        self.assertEqual(old.key,new.key)
        self.assertNotEqual(old.joint,new.joint)
        self.assertEqual(view,api.public_input(checked))
        with self.assertRaisesRegex(api.Invalid,"incomparable"):
            api.compare(old,new)
