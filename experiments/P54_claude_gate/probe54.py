"""One P54 routing batch. No retries, no tools, no follow-up model call."""
import os,sys,json,http.client,hashlib,datetime,ast
from pathlib import Path
import gate54 as g
os.umask(0o077)
D=Path(__file__).resolve().parent
P=D.parent/'P53_integration'/'run'
S=Path(os.environ.get('P54_SERVICE_SOURCE','service'))
def H(b):return hashlib.sha256(b).hexdigest()
def digest(f):return H(f.read_bytes())
def save(f,obj):
    with f.open('x') as stream:
        json.dump(obj,stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.flush();os.fsync(stream.fileno())
def prepare():
    f=P/'inputs.json'
    if digest(f)!='d471c54caf4c23249957a4c2e1c022a37ea3750bb6130a4daf987a1fd194ac96':raise ValueError('input')
    rows=json.loads(f.read_bytes())
    if len(rows)!=6 or any(H(r['text'].encode())!=r['sha256'] for r in rows):raise ValueError('claims')
    texts=[r['text'] for r in rows]+['안녕하세요. 반갑습니다!','저는 이 색감이 참 마음에 들어요.']
    order=[4,6,2,0,5,7,1,3]
    return [texts[i] for i in order],order
def capture():
    gate=S/'pipeline/gate.py'
    version=[ast.literal_eval(n.value) for n in ast.parse(gate.read_text()).body if isinstance(n,ast.Assign) and any(getattr(k,'id',None)=='DEFAULT_MODEL' for k in n.targets)]
    if version!=[g.MODEL]:raise ValueError('pinned model')
    return {p.name:digest(p) for p in [gate,S/'platform_layer/pricing.py',P/'inputs.json',P/'receipt.json',D/'probe54.py',D/'gate54.py']}
def once():
    cfg={}  # Environment only.
    key=os.getenv('ANTHROPIC_API_KEY') or cfg.get('ANTHROPIC_API_KEY')
    model=os.getenv('ANTHROPIC_HAIKU_MODEL') or cfg.get('ANTHROPIC_HAIKU_MODEL') or g.MODEL
    if not key or model!=g.MODEL or os.getenv('ANTHROPIC_BASE_URL') or cfg.get('ANTHROPIC_BASE_URL'):
        raise SystemExit('No call: missing configuration or model mismatch')
    texts,order=prepare()
    pins=capture()
    dest=D/'new_live'
    dest.mkdir(mode=0o700)
    save(dest/'start.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),pins=pins,order=order,model=g.MODEL))
    counter=dict(post_attempts=0,received=0,status=None,usage=None)
    def transport(body):
        if counter['post_attempts'] or body!=g.payload(texts):raise RuntimeError('budget')
        packet=json.dumps(body,ensure_ascii=False).encode()
        if len(packet)>6000:raise ValueError('size')
        save(dest/'request.json',body)
        conn=http.client.HTTPSConnection('api.anthropic.com',timeout=45)
        try:
            counter['post_attempts']+=1
            conn.request('POST','/v1/messages',body=packet,headers={'x-api-key':key,'anthropic-version':'2023-06-01','content-type':'application/json'})
            resp=conn.getresponse()
            counter['status']=resp.status
            raw=resp.read(100000)
            counter['received']=1
            if resp.status!=200:raise RuntimeError('http')
            with (dest/'response.json').open('xb') as f:f.write(raw)
            result=json.loads(raw,object_pairs_hook=g.unique)
            counter['usage']=result.get('usage')
            return result
        finally:conn.close()
    batch=g.route(texts,transport)
    usage=counter['usage'] or {}
    cost=None
    if 'input_tokens' in usage and 'output_tokens' in usage:
        cost=(usage['input_tokens']*0.80+usage['output_tokens']*4.0)/1000000
    out=dict(batch=batch,transport=counter,project_rate_estimate_usd=cost,billed_usd=None,
             no_followup=True,unchanged=(capture()==pins))
    save(dest/'receipt.json',out)
    print('HTTP',counter['status'],'POST attempts',counter['post_attempts'],'usage',usage.get('input_tokens'),usage.get('output_tokens'),'estimate',cost,'error',batch['error'])
    print('order',order,'routes',[x['state'] for x in batch['rows']])
if __name__=='__main__':
    if sys.argv[1:]==['--once'] and os.getenv('P54_ENABLE_BILLABLE_CALL')=='yes':once()
    elif sys.argv[1:]==['--check']:
        texts,order=prepare()
        p=g.payload(texts)
        assert list(json.loads(p['messages'][0]['content']).values())==texts
        print('Local check only. No API calls.',len(texts),len(json.dumps(p,ensure_ascii=False).encode()),g.MODEL)
    else:raise SystemExit('--check or --once')
