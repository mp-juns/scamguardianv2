"""Offline evidence replay. Does not import the live client."""
import sys, csv, json, collections
from pathlib import Path
import gate54 as g

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'P53_integration'))
from verify53 import verify, read, check

def main():
    rows=verify()
    provenance=check(D)
    live=D/'live'
    request=read(live/'request.json')
    response=read(live/'response.json')
    receipt=read(live/'receipt.json')
    start=read(live/'start.json')
    assert start['pins']['gate54.py']==provenance['gate54.py']
    assert start['pins']['probe54.py']==provenance['probe54.py']
    assert 'id' not in response and receipt['no_followup'] and receipt['unchanged']
    with (D/'comparison.csv').open(encoding='utf-8') as f:
        table=list(csv.DictReader(f))
    assert len(table)==8 and [r['input'] for r in table[:6]]==[r['text'] for r in rows]
    order=start['order']
    assert sorted(order)==list(range(8))
    assert request==g.payload([table[i]['input'] for i in order])
    results=g.parse(response,8)
    assert results==receipt['batch']['rows'] and not receipt['batch']['error']
    for i,row in zip(order,results):
        expected='VERIFY' if i<6 else 'NO_VERIFIABLE_CLAIM'
        assert row['state']==table[i]['P54_gate']==expected and not row['fallback']
        assert str(row['send_to_verification'])==table[i]['P54_route']
        assert table[i]['P54_actual_followup']=='not_run'
    tr=receipt['transport']
    assert tr['status']==200 and tr['post_attempts']==tr['received']==receipt['batch']['calls']==1
    u=tr['usage']
    assert u==response['usage'] and (u['input_tokens'],u['output_tokens'])==(1405,64)
    estimate=(u['input_tokens']*.8+u['output_tokens']*4)/1000000
    assert estimate==receipt['project_rate_estimate_usd'] and receipt['billed_usd'] is None
    print('P54 offline OK: saved batch, 6 VERIFY, 2 NO_VERIFIABLE_CLAIM, no follow-up; project estimate USD',estimate)

if __name__=='__main__':
    main()
