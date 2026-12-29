"""Fictional pages, annotation rows and supplied preferences only."""
import unittest
from copy import deepcopy
from fractions import Fraction as F
from itertools import permutations

try:
    import adapter as a
except ModuleNotFoundError as exc:
    if exc.name != "adapter":
        raise
    a = None

P, Q = "Demo_sentence_8_A", "Demo_B"
HEADER = {"header": {"version": "v1"}}
NEI = "NOT ENOUGH INFO"


def sid(i, p=P):
    return f"{p}_sentence_{i}"


def page(p):
    order = ["section_0"] + [f"sentence_{i}" for i in range(8)] + ["table_0"]
    return dict(title=p, order=order, section_0={"value":"Demo"}, table_0={},
                **{key: "글🙂"+str(i) for i,key in enumerate(order[1:-1])})


def row(n, *sets, label="SUPPORTS", text=None):
    return dict(id=n, claim=text or f"가상 주장 {n}", label=label,
                evidence=[dict(content=list(group),context={e:[P+"_title"] for e in group})
                          for group in sets])


def batch(*rows):
    return a.adapt([HEADER,*rows], [page(P),page(Q)], snapshot="mock-v1", split="demo")


def ranking(*first):
    return tuple(sid(i) for i in (*first,*(j for j in range(8) if j not in first)))


class Schema(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(a, "synthetic adapter missing")

    def test_header_optional_challenge(self):
        one = row(1,[sid(1)])
        two = dict(row(2,[sid(1)]), challenge="Other")
        data = batch(one,two)
        self.assertEqual(data.header, HEADER["header"])
        self.assertEqual([c.raw for c in data.claims], [one,two])
        self.assertNotIn("challenge", data.claims[0].raw)
        self.assertEqual(data.claims[1].raw["challenge"], "Other")
        self.assertEqual(len(batch().claims),0)
        with self.assertRaises(ValueError):
            batch(one,HEADER)
        with self.assertRaises(ValueError):
            a.adapt([one],[page(P)],snapshot="S",split="demo")

    def test_counts_different_units(self):
        d = batch(row(1,[sid(0)],[sid(1)]), row(2,[sid(2)]),
                  row(3,[P+"_cell_0_0_1"]),row(4))
        self.assertEqual((d.counts.claims,d.counts.sets,d.counts.sentence_sets,
                          d.counts.sentence_claims,d.counts.pairs),(4,4,3,2,2))
        self.assertEqual([c.reason for c in d.claims], [None,None,"structured","empty"])

    def test_nei_context_and_alternatives(self):
        r = row(8,[sid(1),sid(2)],[sid(3)],label=NEI)
        original = deepcopy(r)
        c = batch(r).claims[0]
        self.assertEqual(c.raw,original)
        self.assertEqual(c.relation,"related-but-not-sufficient")
        self.assertEqual(c.raw["label"],NEI)
        self.assertEqual(c.pairs[0].gold, frozenset([frozenset([sid(1),sid(2)]),
                                                     frozenset([sid(3)])]))
        self.assertNotIn(P+"_title",c.pairs[0].observed)
        self.assertEqual(r,original)
        self.assertEqual(batch(row(3,label=NEI)).claims[0].reason,"empty")

    def test_no_mixed_salvage(self):
        mixed = [sid(1),P+"_cell_0_0_1"]
        d = batch(row(1,mixed),row(2,mixed,[sid(2)]),row(3,[sid(3),sid(1,Q)]))
        self.assertEqual([c.reason for c in d.claims], ["mixed",None,"multi_page"])
        self.assertEqual(d.claims[1].pairs[0].observed,{sid(2)})
        self.assertEqual(d.counts.sentence_claims,2)
        self.assertEqual(d.counts.pairs,1)
        self.assertEqual(len(d.claims[1].raw["evidence"]),2)

    def test_equal_page_weights(self):
        d = batch(row(1,[sid(0)],[sid(1)],[sid(1,Q)]),row(2,[sid(3)]))
        weights = {p.page:p.weight for p in d.claims[0].pairs}
        self.assertEqual(weights,{P:F(1,2),Q:F(1,2)})
        self.assertEqual(d.claims[1].pairs[0].weight,1)
        self.assertEqual(a.claim_mean(d,{(1,P):1,(1,Q):0,(2,P):1}),F(3,4))
        with self.assertRaises(ValueError):
            a.claim_mean(d,{(1,P):1})

    def test_duplicate_history(self):
        d = batch(row(1,[sid(0),sid(1)],[sid(1),sid(0)]))
        self.assertEqual((d.counts.sets,len(d.claims[0].pairs[0].gold)),(2,1))

    def test_provenance_and_features(self):
        d = batch(row(5,[sid(2)],label="REFUTES"))
        c = d.claims[0]
        self.assertEqual(c.relation,"benchmark-refutes")
        p = c.pairs[0]
        self.assertEqual((p.page,p.pool[2].sid,p.pool[2].snapshot),(P,sid(2),"mock-v1"))
        self.assertEqual(p.pool[2].span,(0,3))
        self.assertIsNone(p.pool[2].published)
        self.assertIsNone(p.pool[2].available)
        self.assertEqual(len(p.pool[2].text_hash),64)
        other = batch(row(5,[sid(3)],label=NEI)).claims[0].pairs[0]
        self.assertEqual(p.features(),other.features())
        self.assertEqual(set(p.features()[0]),{"claim","sentence","position"})
        self.assertEqual(len(p.features()),8)
        self.assertNotEqual(c.key,batch(row(6,[sid(2)])).claims[0].key)

    def test_invalid_no_silent_row_loss(self):
        r = row(1,[sid(0)])
        for faulty in [dict(r,label="bad"),dict(r,evidence={}),row(1,[sid(8)]),
                       row(1,["Unknown_sentence_0"]),row(1,[sid(2),sid(2)])]:
            with self.subTest(record=faulty), self.assertRaises(ValueError):
                batch(faulty)
        with self.assertRaises(ValueError):
            batch(r,r)

    def test_budget_denominator(self):
        d = batch(row(1,[sid(i) for i in range(4)]))
        p = d.claims[0].pairs[0]
        self.assertFalse(p.within_budget)
        self.assertEqual(d.counts.pairs,1)
        self.assertEqual(a.recovery(p,ranking()[:3]),(False,F(3,4)))
        self.assertEqual(a.claim_mean(d,{(1,P):0}),0)
        self.assertIsNone(a.claim_mean(batch(row(1)),{}))

    def test_no_fragment_union(self):
        p = batch(row(1,[sid(0),sid(1)],[sid(2),sid(3)])).claims[0].pairs[0]
        self.assertEqual(a.recovery(p,[sid(0),sid(3)]),(False,F(1,2)))
        self.assertEqual(a.recovery(p,[sid(2),sid(3)]),(True,F(1)))
        self.assertEqual(a.recovery(p,[]),(False,F(0)))

    def test_unique_and_slots(self):
        pairs = [c.pairs[0] for c in batch(row(1,[sid(0)]),row(2,[sid(0)])).claims]
        r = a.allocate(pairs,{1:ranking(),2:ranking()})
        self.assertEqual((r.unique,r.slots),(3,6))
        self.assertEqual(r.chosen[1],r.chosen[2])

    def test_final_slot_tie(self):
        pairs = [c.pairs[0] for c in batch(row(1,[sid(6)],text="같음"),
                                          row(2,[sid(5)],text="같음")).claims]
        ranks = {1:ranking(0,1,6),2:ranking(2,3,5)}
        before = deepcopy(ranks)
        for order in permutations(pairs):
            for items in permutations(ranks.items()):
                r = a.allocate(order,dict(items))
                self.assertEqual((r.unique,r.slots),(5,6))
                self.assertIn(sid(5),r.chosen[2])
                self.assertNotIn(sid(6),r.chosen[1])
                self.assertEqual(r.chosen[1],(sid(0),sid(1),sid(2)))
        self.assertEqual(ranks,before)

    def test_only_full_same_pool(self):
        p = batch(row(1,[sid(1)])).claims[0].pairs[0]
        for ranks in [{}, {1:ranking()[:-1]}, {1:(sid(0),)*8}, {1:ranking(),2:ranking()}]:
            with self.subTest(ranks=ranks), self.assertRaises(ValueError):
                a.allocate([p],ranks)

    def test_observed_only(self):
        pairs = [c.pairs[0] for c in batch(row(1,[sid(0),sid(1)]),
                                          row(2,[sid(0),sid(2)])).claims]
        m = a.observed_links(pairs,{1:[sid(0),sid(1),sid(2)],2:[sid(2)]})
        self.assertEqual(m.observed_sibling_only,{(1,sid(2))})
        self.assertEqual(m.observed_required_shared_loss,{(2,sid(0))})
        alternatives = [c.pairs[0] for c in batch(row(1,[sid(0)],[sid(1)]),
                                                  row(2,[sid(0)],[sid(2)])).claims]
        m = a.observed_links(alternatives,{1:[sid(1)],2:[sid(2)]})
        self.assertFalse(m.observed_required_shared_loss)

    def test_simultaneous_distinct_demand(self):
        # Three equal texts request two fresh ids when just one slot remains.
        # Two demand the same id. Its cost is still exactly one.
        pairs = [c.pairs[0] for c in batch(*(row(i,[sid(i)],text="같음")
                                             for i in (1,2,3))).claims]
        ranks = {1:ranking(0,1,6),2:ranking(2,3,5),3:ranking(0,3,5)}
        for perm in permutations(pairs):
            r = a.allocate(perm,ranks)
            self.assertEqual((r.unique,r.slots),(5,9))
            self.assertEqual(set().union(*r.chosen.values()),{sid(i) for i in (0,1,2,3,5)})
            self.assertEqual(r.chosen[2][-1],r.chosen[3][-1])
            self.assertEqual(r.chosen[2][-1],sid(5))

    def test_oversized_alternative_is_still_gold(self):
        p = batch(row(1,[sid(i) for i in range(6)],[sid(7)])).claims[0].pairs[0]
        self.assertTrue(p.within_budget)
        self.assertEqual(sorted(map(len,p.gold)),[1,6])
        self.assertEqual(a.recovery(p,ranking()[:3]),(False,F(1,2)))
        self.assertEqual(a.recovery(p,[sid(7)]),(True,F(1)))
        with self.assertRaises(ValueError):
            a.recovery(p,ranking()[:4])

    def test_budget_rejects_cross_page_or_overflow(self):
        pairs = [c.pairs[0] for c in batch(row(1,[sid(1)]),row(2,[sid(2)])).claims]
        with self.assertRaisesRegex(ValueError,"page budget"):
            a.observed_links(pairs,{1:ranking()[:3],2:ranking()[3:6]})
        other = batch(row(2,[sid(1,Q)])).claims[0].pairs[0]
        with self.assertRaisesRegex(ValueError,"candidate pool"):
            a.allocate([pairs[0],other],{1:ranking(),2:ranking()})

    def test_projection_does_not_change_preferences(self):
        ranks = {1:ranking(1,3),2:ranking(7,5)}
        def project(data):
            pairs = [c.pairs[0] for c in data.claims]
            return ([p.features() for p in pairs],a.allocate(pairs,ranks))
        self.assertEqual(project(batch(row(1,[sid(0)]),row(2,[sid(7)]))),
                         project(batch(row(1,[sid(6)],label=NEI),
                                       row(2,[sid(1),sid(5)],label="REFUTES"))))
