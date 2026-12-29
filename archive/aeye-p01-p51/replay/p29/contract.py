"""Claim-bound evidence contract. Oracle-assisted component diagnostic, NOT semantic fact checker."""
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json, re
from urllib.parse import urlparse

def _id(parts):
    return sha256(json.dumps(parts,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

@dataclass(frozen=True)
class Document:
    id:str
    text:str
    @property
    def content_hash(self):return sha256(self.text.encode()).hexdigest()

@dataclass(frozen=True)
class Mention:
    document_id:str
    start:int
    end:int
    role:str
    surface:str
    @property
    def id(self):return _id((self.document_id,self.start,self.end,self.role,self.surface))
    def validate(self,document):
        if self.document_id!=document.id or type(self.start) is not int or type(self.end) is not int or not 0<=self.start<self.end<=len(document.text) or not self.role.strip() or document.text[self.start:self.end]!=self.surface:
            raise ValueError('mention not aligned to original document')

@dataclass(frozen=True)
class Proposition:
    subject:str
    predicate:str
    object:str
    polarity:str
    qualifiers:tuple
    @property
    def key(self):return (self.subject,self.predicate,self.object,self.polarity,tuple(sorted(self.qualifiers)))
    def validate(self):
        if not all(isinstance(x,str) and x.strip() for x in (self.subject,self.predicate,self.object)) or self.polarity not in {'affirmed','denied','uncertain'} or not isinstance(self.qualifiers,tuple) or not all(isinstance(x,str) and x.strip() for x in self.qualifiers):
            raise ValueError('invalid proposition')

@dataclass(frozen=True)
class Claim:
    span:Mention
    proposition:Proposition
    roles:tuple
    @property
    def id(self):return _id((self.span.id,self.proposition.key,tuple(sorted({x.id for x in self.roles}))))
    def validate(self,document):
        self.span.validate(document)
        if self.span.role!='claim':raise ValueError('claim span role required')
        self.proposition.validate()
        for r in self.roles:r.validate(document)

@dataclass(frozen=True)
class Evidence:
    claim_id:str
    target:Proposition
    source_id:str
    url:str
    locator:str
    excerpt_hash:str
    available_at:datetime|None
    publication_verified:bool
    assessment:str
    independent:bool
    @property
    def key(self):
        return (self.claim_id,self.target.key,self.source_id,self.url,self.locator,self.excerpt_hash,self.available_at.isoformat() if self.available_at else None,self.assessment)

@dataclass(frozen=True)
class Finding:
    flag:str
    document_hash:str
    claim_id:str
    evidence_key:tuple
    @property
    def key(self):return (self.flag,self.document_hash,self.claim_id,self.evidence_key)

@dataclass(frozen=True)
class Assessment:
    status:str
    reason:str
    accepted:tuple
    rejected:tuple
    findings:tuple

@dataclass(frozen=True)
class SplitRow:
    split:str
    event_id:str
    source_id:str
    text_hash:str

def deduplicate(document,mentions):
    # Repeated occurrences and nested annotation spans are distinct. Only exact role/offset duplicates removed.
    out={}
    for m in mentions:
        m.validate(document)
        out.setdefault(m.id,m)
    return sorted(out.values(),key=lambda m:(m.start,m.end,m.role))

def _aware(value):return isinstance(value,datetime) and value.utcoffset() is not None

def _reject_reason(claim,evidence,cutoff):
    if evidence.claim_id!=claim.id or evidence.target.key!=claim.proposition.key:return 'target_mismatch'
    if not evidence.independent or not evidence.source_id.strip():return 'source_not_independent'
    try:url=urlparse(evidence.url)
    except ValueError:return 'invalid_source_pointer'
    if url.scheme not in {'http','https'} or not url.netloc or not evidence.locator.strip() or re.fullmatch(r'[a-f0-9]{64}',evidence.excerpt_hash) is None:return 'invalid_source_pointer'
    # available_at represents verified availability of the exact cited version, not just publication date.
    if not evidence.publication_verified or not _aware(evidence.available_at) or evidence.available_at>cutoff:return 'unverified_or_postcutoff_version'
    if evidence.assessment not in {'supported','refuted','insufficient'}:return 'invalid_assessment'
    return None

def assess(document,claim,evidence,cutoff,run_state='complete'):
    """Accept separately adjudicated proposition-level evidence. No semantic inference is implied."""
    claim.validate(document)
    if not _aware(cutoff):raise ValueError('timezone-aware cutoff required')
    if run_state not in {'complete','not_run','error'}:raise ValueError('unknown run state')
    evidence=tuple(evidence)
    if run_state!='complete':
        if evidence:raise ValueError('incomplete run cannot silently accept evidence')
        return Assessment(run_state,run_state,(),(),())
    accepted={};rejected=[]
    for e in evidence:
        reason=_reject_reason(claim,e,cutoff)
        if reason:rejected.append((e,reason))
        else:accepted.setdefault(e.key,e)
    valid=tuple(accepted.values())
    labels={e.assessment for e in valid}
    if 'supported' in labels and 'refuted' in labels:
        return Assessment('insufficient','conflicting_evidence',valid,tuple(rejected),())
    if 'refuted' in labels:
        findings=tuple(Finding('claim_evidence_conflict',document.content_hash,claim.id,e.key) for e in valid if e.assessment=='refuted')
        return Assessment('refuted','scope_aligned_refutation',valid,tuple(rejected),findings)
    if 'supported' in labels:return Assessment('supported','scope_aligned_support',valid,tuple(rejected),())
    return Assessment('insufficient','no_scope_aligned_decisive_evidence',valid,tuple(rejected),())

def exact_finding_metrics(predicted,expected):
    pred={p.key for p in predicted};gold={g.key for g in expected}
    tp=len(pred&gold);fp=len(pred-gold);fn=len(gold-pred)
    precision=tp/len(pred) if pred else 0.0;recall=tp/len(gold) if gold else 0.0
    return {'tp':tp,'fp':fp,'fn':fn,'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0.0}

def validate_split(rows):
    seen={};splits=set()
    for r in rows:
        if r.split not in {'train','dev','test'} or not all(isinstance(x,str) and x.strip() for x in (r.event_id,r.source_id,r.text_hash)):raise ValueError('missing/invalid group provenance')
        splits.add(r.split)
        for key in [('event',r.event_id),('source',r.source_id),('text',r.text_hash)]:
            prev=seen.setdefault(key,r.split)
            if prev!=r.split:raise ValueError('cross-split leakage: '+key[0])
    if not {'train','test'}<=splits:raise ValueError('train and test both required')
