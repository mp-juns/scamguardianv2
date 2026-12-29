"""P37b post-review counterexamples, entirely in memory."""
import unittest

import adapter as a
from test_adapter import HEADER, P, page, row, sid, ranking


def synthetic(split, *numbers):
    rows = [HEADER, *(row(i,[sid(0)]) for i in numbers)]
    return a.adapt(rows,[page(P)],snapshot="mock-v1",split=split)


def pairs(data):
    return tuple(c.pairs[0] for c in data.claims)


class Regression(unittest.TestCase):
    def test_unordered_rankings_are_invalid(self):
        p, = pairs(synthetic("train",1))
        for kind in (set, frozenset):
            with self.subTest(kind=kind.__name__), self.assertRaisesRegex(ValueError,"ordered"):
                a.allocate([p],{1:kind(ranking())})

    def test_ordered_rankings_preserve_preference(self):
        p, = pairs(synthetic("train",1))
        order = ranking(7,4,0)
        for kind in (list, tuple):
            result = a.allocate([p],{1:kind(order)})
            self.assertEqual(result.chosen[1],order[:3])
            self.assertEqual(a.recovery(p,result.chosen[1]),(True,1))

    def check_rejection(self, first, second):
        self.assertEqual(first.pool,second.pool)
        for single in (first,second):
            self.assertFalse(a.observed_links([single],{single.cid:[]}).observed_required_shared_loss)
        for group in ([first,second],[second,first]):
            for fun, mapping in ((a.same_page,{1:[],2:[]}),
                                 (a.allocate,{1:ranking(),2:ranking()}),
                                 (a.observed_links,{1:[],2:[]})):
                with self.subTest(api=fun.__name__,first=group[0].cid):
                    with self.assertRaisesRegex(ValueError,"batch|split"):
                        fun(group,mapping)

    def test_audit_counterexample(self):
        self.check_rejection(pairs(synthetic("train",1))[0],pairs(synthetic("dev",2))[0])

    def test_same_split_different_batch(self):
        self.check_rejection(pairs(synthetic("train",1))[0],pairs(synthetic("train",2))[0])

    def test_same_rows_different_split(self):
        self.check_rejection(pairs(synthetic("train",1,2))[0],pairs(synthetic("dev",1,2))[1])

    def test_metadata_is_audit_only(self):
        train = synthetic("train",1,2)
        x,y = pairs(train)
        dev = pairs(synthetic("dev",1,2))[0]
        single = pairs(synthetic("train",1))[0]
        self.assertTrue(hasattr(x,"batch_id") and hasattr(x,"split"))
        self.assertEqual((x.batch_id,x.split),train.claims[0].key[:2])
        self.assertEqual(x.batch_id,y.batch_id)
        self.assertNotEqual(x.batch_id,single.batch_id)
        self.assertEqual(x.batch_id,dev.batch_id)
        self.assertNotEqual(x.split,dev.split)
        self.assertEqual(x.features(),dev.features())
        self.assertEqual(x.features(),single.features())
        self.assertEqual(set(x.features()[0]),{"claim","sentence","position"})

    def test_real_siblings_still_share(self):
        group = pairs(synthetic("train",1,2))
        self.assertEqual(a.observed_links(group,{1:[],2:[]}).observed_required_shared_loss,
                         {(1,sid(0)),(2,sid(0))})
        result = a.allocate(group,{1:list(ranking()),2:ranking()})
        self.assertEqual((result.unique,result.slots),(3,6))
