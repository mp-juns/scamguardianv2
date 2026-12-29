import unittest
from datetime import datetime, timezone
from contract_v2 import Document,Mention,Proposition,Claim,Evidence,assess
EARLY=datetime(2024,1,1,tzinfo=timezone.utc)
CUTOFF=datetime(2024,1,2,tzinfo=timezone.utc)
def mock_claim(d,offset=0):
    t='A 효과 보장'
    a=Mention(d.id,offset,offset+len(t),'claim',t)
    roles=(Mention(d.id,offset,offset+1,'subject','A'),Mention(d.id,offset+2,offset+4,'object','효과'),Mention(d.id,offset+5,offset+7,'predicate','보장'))
    return Claim(a,Proposition('A','guarantee','effect','affirmed',()),roles)
def ev(c,**kw):
    args=dict(claim_id=c.id,target=c.proposition,source_id='external-source',url='https://example.org/source',locator='p.1',excerpt_hash='a'*64,available_at=EARLY,publication_verified=True,assessment='refuted',independent=True)
    args.update(kw);return Evidence(**args)
class ReviewTests(unittest.TestCase):
    def test_old_version_evidence_cannot_bind(self):
        a=Document('input','A 효과 보장 문맥 1');b=Document('input','A 효과 보장 문맥 2')
        c1,c2=mock_claim(a),mock_claim(b)
        self.assertNotEqual(c1.id,c2.id)
        self.assertEqual(assess(b,c2,[ev(c1)],CUTOFF).status,'insufficient')
    def test_wrong_claim_role_mention_rejected(self):
        d=Document('input','A 효과 보장 / A 효과 보장')
        a=mock_claim(d);b=mock_claim(d,d.text.rfind('A'))
        with self.assertRaises(ValueError):
            assess(d,Claim(a.span,a.proposition,(b.roles[0],*a.roles[1:])),[],CUTOFF)
    def test_missing_core_role_rejected(self):
        d=Document('input','A 효과 보장');a=mock_claim(d)
        with self.assertRaises(ValueError):
            assess(d,Claim(a.span,a.proposition,(a.roles[0],a.roles[1])),[],CUTOFF)
    def test_same_source_not_independent(self):
        d=Document('input','A 효과 보장');a=mock_claim(d)
        self.assertEqual(assess(d,a,[ev(a,source_id='input')],CUTOFF).status,'insufficient')
    def test_two_supported_components_do_not_support_combined_claim(self):
        d=Document('input','A 효과 보장');a=mock_claim(d)
        b=Proposition('A','exists','A','affirmed',())
        c=Proposition('effect','observed','effect','affirmed',())
        r=assess(d,a,[ev(a,target=b,assessment='supported'),ev(a,target=c,assessment='supported')],CUTOFF)
        self.assertEqual(r.status,'insufficient');self.assertEqual(r.findings,())
    def test_independent_expected_key(self):
        d=Document('input','A 효과 보장');c=mock_claim(d)
        e=ev(c)
        r=assess(d,c,[e],CUTOFF)
        self.assertEqual(r.status,'refuted');self.assertEqual(len(r.findings),1)
        self.assertEqual(r.findings[0].key,('claim_evidence_conflict',d.content_hash,c.id,e.key))
if __name__=='__main__':unittest.main()
