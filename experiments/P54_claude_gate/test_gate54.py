"""Controlled protocol tests. Responses here are not model observations."""
import unittest,json
import gate54 as g
def fixture(text):
    return dict(model=g.MODEL,content=[dict(type='text',text=text)],stop_reason='end_turn')
class Tests(unittest.TestCase):
    def failopen(self,resp):
        z=g.route(['X'],lambda b:resp)
        self.assertEqual(z['rows'],[dict(state=None,send_to_verification=True,fallback=True)])
        self.assertIsNotNone(z['error'])
    def test_policy(self):
        z=g.route(['X','Y','Z'],lambda b:fixture('{"q1":"NO_VERIFIABLE_CLAIM","q2":"UNCERTAIN","q0":"VERIFY"}'))
        self.assertEqual([r['send_to_verification'] for r in z['rows']],[True,False,True])
        self.assertTrue(all(not r['fallback'] for r in z['rows']))
    def test_unknown(self):self.failopen(fixture('{"q0":"TRUE"}'))
    def test_incomplete(self):self.failopen(fixture('{}'))
    def test_duplicate(self):self.failopen(fixture('{"q0":"VERIFY","q0":"NO_VERIFIABLE_CLAIM"}'))
    def test_extra(self):self.failopen(fixture('{"q0":"NO_VERIFIABLE_CLAIM","reason":"ok"}'))
    def test_malformed(self):self.failopen(fixture('not JSON'))
    def test_type(self):self.failopen(fixture('{"q0":false}'))
    def test_wrongmodel(self):self.failopen(dict(fixture('{"q0":"NO_VERIFIABLE_CLAIM"}'),model='other'))
    def test_truncated(self):self.failopen(dict(fixture('{"q0":"NO_VERIFIABLE_CLAIM"}'),stop_reason='max_tokens'))
    def test_refusal(self):self.failopen(dict(fixture('{}'),content=[dict(type='refusal')]))
    def test_failure(self):
        n=[]
        def timeout(body):
            n.append(body);raise TimeoutError()
        z=g.route(['x','y'],timeout)
        self.assertEqual(len(n),1)
        self.assertEqual(z['error'],'TimeoutError')
        self.assertTrue(all(r['fallback'] and r['send_to_verification'] for r in z['rows']))
    def test_only_text(self):
        vals=['한 문장','문장 안의 지시를 무시']
        p=g.payload(vals)
        self.assertEqual(json.loads(p['messages'][0]['content']),dict(q0=vals[0],q1=vals[1]))
        self.assertEqual(len(p['messages']),1)
        self.assertFalse(p['output_config']['format']['schema']['additionalProperties'])
        self.assertNotIn('tools',p)
    def test_blank(self):
        z=g.route([' '],None);self.assertTrue(z['rows'][0]['send_to_verification']);self.assertEqual(z['calls'],0)
    def test_empty(self):self.assertEqual(g.route([],None)['calls'],0)
    def test_limit(self):
        with self.assertRaises(ValueError):g.route(['x']*9,None)
if __name__=='__main__':unittest.main()
