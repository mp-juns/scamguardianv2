"""P36b. Regressions for the three post-review findings only."""
from copy import deepcopy
import unittest

import evaluator as api
from test_evaluator import fixture


def evaluate(data):
    m, groups, gold, submissions = data
    return api.evaluate(api.validate_manifest(m, groups), gold, submissions)


def two_versions():
    data = fixture()
    m, _, gold, submitted = data
    old = m["docs"][1]
    new = dict(old, version="v2")
    m["docs"].append(new)
    # One document, two registered versions at exactly the same offsets.
    second = dict(m["sentences"][1], sid="a2", version="v2")
    m["sentences"].append(second)
    m["independent"]["A"].append("a2")
    m["pools"]["P"]["a2"] = 5
    m["allowed"]["A"].append("a2")
    gold["rows"][0]["support"].append([deepcopy(second)])
    submitted[0]["support"] = [[deepcopy(second)]]
    return data


class Regression(unittest.TestCase):
    def reject_url(self, url):
        # Keep every pointer consistent so URL validation is the only barrier.
        d = fixture()
        m, _, gold, pred = d
        for ref in [m["docs"][1], *m["sentences"][1:],
                    gold["rows"][0]["support"][0][0], pred[0]["support"][0][0]]:
            ref["url"] = url
        with self.assertRaisesRegex(api.Invalid, "^url$"):
            evaluate(d)

    def test_33_dot_host(self):
        self.reject_url("https://./path")

    def test_34_bad_escape(self):
        for host in ("%zz.invalid", "name%2.invalid", "%", "%00.invalid"):
            with self.subTest(host=host):
                self.reject_url("https://"+host+"/path")

    def test_35_control(self):
        for code in (0, 1, 31, 127, 128):
            with self.subTest(code=code):
                self.reject_url("https://external.invalid/a"+chr(code)+"b")

    def test_36_registered_versions(self):
        data = two_versions()
        try:
            result = evaluate(data)
        except api.Invalid as e:
            self.fail("two valid editions rejected: "+str(e))
        self.assertEqual((result.complete, result.joint), ((1,1),(1,1)))
        data[0]["docs"].reverse()
        self.assertEqual(evaluate(data), result)
        data[3][0]["support"] = [deepcopy(data[2]["rows"][0]["support"][0])]
        self.assertEqual(evaluate(data).joint, (1,1))

    def test_37_no_substitution(self):
        for field,value in (("version","v1"),("version","v3"),("content","0"*64)):
            with self.subTest(field=field, value=value):
                d = two_versions()
                d[3][0]["support"][0][0][field] = value
                with self.assertRaisesRegex(api.Invalid, "^pointer$"):
                    evaluate(d)
        d = two_versions()
        d[0]["docs"][-1]["content"] = "0"*64
        with self.assertRaisesRegex(api.Invalid, "^document$"):
            evaluate(d)
        d = two_versions()
        d[0]["docs"][-1]["version"] = "v1"
        with self.assertRaisesRegex(api.Invalid, "^document$"):
            evaluate(d)

    def test_38_optional_shared(self):
        r = evaluate(fixture(["a|c","b|c"], ["a","b"], K=2,k=1))
        self.assertEqual((r.complete,r.joint,r.parents,r.unique,r.slots),
                         ((2,2),(2,2),(1,1),2,2))
        for cid in ("A","B"):
            with self.subTest(cid=cid):
                self.assertEqual(r.claims[cid].lost_shared, frozenset())

    def test_39_required_shared(self):
        r = evaluate(fixture(["ab|ac","ad"], ["b","ad"]))
        self.assertEqual(r.claims["A"].lost_shared, frozenset("a"))
        self.assertEqual((r.complete,r.joint,r.parents), ((1,2),(1,2),(0,1)))
