"""Offline public P53 evidence check. No model load or network."""
from pathlib import Path
import hashlib, json, csv, collections, statistics

D = Path(__file__).resolve().parent

def read(p):
    return json.loads(p.read_bytes())

def check(root):
    assert __debug__
    hashes = {}
    for line in (root / 'SHA256SUMS').read_text().splitlines():
        value, name = line.split('  ', 1)
        path = root / name
        assert path.resolve().is_relative_to(root) and not path.is_symlink()
        assert name not in hashes and hashlib.sha256(path.read_bytes()).hexdigest() == value
        hashes[name] = value
    with (root / 'PROVENANCE.tsv').open(encoding='utf-8') as f:
        original = {}
        for row in csv.DictReader(f, delimiter='\t'):
            name = row['path']
            assert hashes[name] == row['public_sha256']
            original[name] = row['original_sha256']
    return original

def verify():
    original = check(D)
    run = D / 'run'
    receipt = read(run / 'receipt.json')
    assert receipt['original_unchanged'] and not receipt['network_blocked']
    assert len(receipt['records']) == 14
    for name, value in receipt['records'].items():
        assert original['run/' + name] == value
    with (D / 'evidence/cases.csv').open(encoding='utf-8') as f:
        table = list(csv.DictReader(f))
    rows = read(run / 'inputs.json')
    assert len(table) == 12 and len(rows) == 6
    events = collections.Counter()
    times = []
    labels = ['refuted','supported','not-established','refuted','not-established','supported']
    for i, row in enumerate(table):
        c = rows[i//2]
        deep = bool(i % 2)
        tag = f"{i//2+1:02}_" + ('OFF' if deep else 'ON')
        x = read(run / (tag+'.json'))
        assert x['case'] == tag == row['case'] and row['reference'] == labels[i//2]
        assert x['status']=='complete' and x['deep']==deep and x['id']==c['id']
        assert x['input_unchanged'] and x['identical_report']
        assert x['input_sha256']==c['sha256']==hashlib.sha256(c['text'].encode()).hexdigest()
        assert x['bucket']==row['gate']=='normal' and x['gate_source']=='finetuned'
        assert x['gate_confidence']==float(row['confidence'])
        assert not any(x['counts'].values())
        times.append(x['seconds'])
        assert round(x['seconds'],6)==float(row['seconds'])
        rep=x['report']
        assert rep['source']==row['input']==c['text']
        assert not any([rep['reference_checks'],rep['verification_count'],rep['scam_type'],rep['detected_signals']])
        assert len(rep['entities'])==2*deep==int(row['retain_entities'])
        for span in rep['entities']:
            assert span['label']=='날짜 또는 기간'
            assert span['text']==c['text'][span['start']:span['end']]
        assert ' / '.join(t['text'] for t in rep['entities'])==row['time_expressions']
        events.update(e['method'] for e in x['events'])
        verify_calls=[e for e in x['events'] if e['method']=='verify']
        assert len(verify_calls)==int(deep)==int(row['verify'])
        assert all(e['value']==[] for e in verify_calls)
        assert row['query_count']==row['signal_count']=='0'
        assert row['search_status']==('no_eligible_query' if deep else 'gate_skipped')
    summary=read(D/'evidence/summary.json')
    assert events==summary['raw_events'] and events['classify_gate']==events['detect']==12
    assert events['verify']==6 and not events['_serper_search']
    assert sum(times)==summary['sum_analyze_s'] and statistics.median(times[1:])==summary['median_remaining_s']
    print('P53 offline OK: 12 reports, 6 pairs, 6 verification entries, 0 search requests, 0 signals')
    return rows

if __name__=='__main__':
    verify()
