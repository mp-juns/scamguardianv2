import unittest
from datetime import datetime, timezone
from contract import (
    Document, Mention, Proposition, Claim, Evidence, assess, deduplicate,
    exact_finding_metrics, validate_split, SplitRow
)
T="A가 효과를 보장한다고 말했다. A는 효과를 보장하지 않는다고 말했다."
D=Document("d1",T)
CUTOFF=datetime(2024,1,2,tzinfo=timezone.utc)
EARLY=datetime(2024,1,1,tzinfo=timezone.utc)
LATE=datetime(2024,1,3,tzinfo=timezone.utc)
def m(start,end,role):return Mention(D.id,start,end,role,T[start:end])
def claim(first):
    start=0 if first else T.index('A는')
    end=T.index('.')+1 if first else len(T)
    root=m(start,end,'claim')
    actor=m(start,start+1,'speaker')
    p=Proposition('A','effect_guarantee','effect','affirmed' if first else 'denied',('hypothetical',))
    return Claim(root,p,(actor,))
def ev(c, **kw):
    d=dict(claim_id=c.id,target=c.proposition,source_id='doc-source-1',url='https://example.org/source',locator='p.1',excerpt_hash='a'*64,available_at=EARLY,publication_verified=True,assessment='refuted',independent=True)
    d.update(kw);return Evidence(**d)
class ContractTests(unittest.TestCase):
    def test_nested_repeated_mentions_preserved(self):
        a,b=claim(True),claim(False)
        out=deduplicate(D,[a.span,*a.roles,b.span,*b.roles,a.roles[0]])
        self.assertEqual(len(out),4)
        self.assertNotEqual(a.roles[0].id,b.roles[0].id)
        self.assertEqual(a.roles[0].surface,b.roles[0].surface)
    def test_invalid_offset_surface_rejected(self):
        with self.assertRaises(ValueError):deduplicate(D,[Mention(D.id,0,1,'speaker','X')])
        with self.assertRaises(ValueError):deduplicate(D,[Mention(D.id,-1,1,'speaker','A')])
        with self.assertRaises(ValueError):deduplicate(D,[Mention('other',0,1,'speaker','A')])
    def test_repeated_claims_get_distinct_flags(self):
        a,b=claim(True),claim(False)
        out1=assess(D,a,[ev(a)],CUTOFF)
        out2=assess(D,b,[ev(b)],CUTOFF)
        self.assertEqual(out1.status,'refuted');self.assertEqual(out2.status,'refuted')
        self.assertEqual(len(out1.findings),1);self.assertEqual(len(out2.findings),1)
        self.assertNotEqual(out1.findings[0].key,out2.findings[0].key)
    def test_wrong_claim_blocked_even_if_same_entities(self):
        a,b=claim(True),claim(False)
        self.assertEqual(assess(D,b,[ev(a)],CUTOFF).status,'insufficient')
        self.assertFalse(assess(D,b,[ev(a)],CUTOFF).findings)
    def test_wrong_polarity_scope_cannot_refute(self):
        c=claim(True)
        for p in [claim(False).proposition,Proposition('A','effect_guarantee','effect','affirmed',('other_scope',))]:
            result=assess(D,c,[ev(c,target=p)],CUTOFF)
            self.assertEqual(result.status,'insufficient');self.assertFalse(result.findings)
    def test_future_or_unverified_date_rejected(self):
        c=claim(True)
        for candidate in [ev(c,available_at=LATE),ev(c,available_at=None),ev(c,publication_verified=False)]:
            a=assess(D,c,[candidate],CUTOFF);self.assertEqual(a.status,'insufficient');self.assertFalse(a.findings)
    def test_missing_locator_and_nonindependent_source_rejected(self):
        c=claim(True)
        for candidate in [ev(c,locator=''),ev(c,independent=False),ev(c,url=''),ev(c,excerpt_hash='')]:
            self.assertEqual(assess(D,c,[candidate],CUTOFF).status,'insufficient')
    def test_conflicting_sources_not_decisive(self):
        c=claim(True);a=assess(D,c,[ev(c),ev(c,source_id='doc-source-2',url='https://example.net/source',assessment='supported')],CUTOFF)
        self.assertEqual(a.status,'insufficient');self.assertEqual(a.reason,'conflicting_evidence');self.assertFalse(a.findings);self.assertEqual(len(a.accepted),2)
    def test_components_do_not_establish_combined_relation(self):
        c=claim(True);p=Proposition('A','mentions','effect','affirmed',('hypothetical',))
        a=assess(D,c,[ev(c,target=p,assessment='supported')],CUTOFF);self.assertEqual(a.status,'insufficient');self.assertFalse(a.findings)
    def test_search_state_separate(self):
        c=claim(True)
        self.assertEqual(assess(D,c,[],CUTOFF,run_state='not_run').status,'not_run')
        self.assertEqual(assess(D,c,[],CUTOFF,run_state='error').status,'error')
        self.assertEqual(assess(D,c,[],CUTOFF).status,'insufficient')
    def test_strict_evaluation_wrong_span_role_or_source_zero(self):
        a=claim(True);b=claim(False)
        gold=assess(D,a,[ev(a)],CUTOFF).findings
        pred=assess(D,b,[ev(b)],CUTOFF).findings
        self.assertEqual(exact_finding_metrics(pred,gold)['f1'],0)
        other=assess(D,a,[ev(a,locator='p.2')],CUTOFF).findings
        self.assertEqual(exact_finding_metrics(other,gold)['f1'],0)
        changed=Claim(a.span,a.proposition,(m(0,1,'object'),))
        self.assertEqual(exact_finding_metrics(assess(D,changed,[ev(changed)],CUTOFF).findings,gold)['f1'],0)
        self.assertEqual(exact_finding_metrics(gold,gold)['f1'],1)
    def test_event_source_text_leakage(self):
        a=SplitRow('train','event1','source1','a')
        for b in [SplitRow('test','event1','source2','b'),SplitRow('test','event2','source1','b'),SplitRow('test','event2','source2','a'),SplitRow('test','','source2','b')]:
            with self.assertRaises(ValueError):validate_split([a,b])
        validate_split([a,SplitRow('test','event2','source2','b')])
if __name__=='__main__':unittest.main()
