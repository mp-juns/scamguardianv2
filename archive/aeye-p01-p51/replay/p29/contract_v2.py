"""P29 review fixes: bind document versions and reject out-of-context or incomplete role sets.
Metadata and normalized proposition mapping remain independently assessed oracle inputs.
"""
from dataclasses import dataclass, replace
from contract import (
    Mention, Proposition, Evidence, Assessment, Finding, SplitRow, deduplicate,
    exact_finding_metrics, validate_split, _id, assess as _assess, Claim as _Claim
)
from hashlib import sha256
@dataclass(frozen=True)
class Document:
    source_id:str
    text:str
    @property
    def content_hash(self):return sha256(self.text.encode()).hexdigest()
    @property
    def id(self):return _id((self.source_id,self.content_hash))

@dataclass(frozen=True)
class Claim(_Claim):
    def validate(self,document):
        super().validate(document)
        if not document.source_id.strip():raise ValueError('source identity required')
        # This bounded prototype requires annotated roles within one explicit claim context.
        # Discontinuous or cross-sentence links need independently declared anchors; not inferred.
        if not {'subject','predicate','object'}<={r.role for r in self.roles}:raise ValueError('unresolved core role')
        allowed={'subject','predicate','object','speaker','reported_speaker','recipient','condition','comparator','unit','value','time','scope','modality','observation','source'}
        for r in self.roles:
            if r.role not in allowed or not self.span.start<=r.start<r.end<=self.span.end:raise ValueError('role outside declared claim context')

def assess(document,claim,evidence,cutoff,run_state='complete'):
    # A known same source is not independently corroborating itself.
    candidates=[replace(e,independent=False) if e.source_id==document.source_id else e for e in evidence]
    return _assess(document,claim,candidates,cutoff,run_state)
