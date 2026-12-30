"""P53 one service pass. No reference input to the service. stdout JSON kept separately."""
import contextlib, dataclasses, datetime, functools, hashlib, inspect, json, os, platform, re, subprocess, sys, threading, time
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from importlib.metadata import version
D=Path(__file__).resolve().parent
S=Path(os.environ['S'])
E=D/'evidence'
P=D.parents[1]/'data/P45d_official_eval_audit_only_v1'
def check(test):
    if not test: raise ValueError('P53 integrity failure')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def h(x):return hashlib.sha256(x.encode()).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(p,x):
    with p.open('x') as f:
        json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False,default=str)
        f.flush();os.fsync(f.fileno())
def safe(x):
    if isinstance(x,str):
        return re.sub(r'(?:/home/[^/ \n]+|sk-[a-zA-Z\d_-]{12,}|[a-zA-Z0-9_.+-]+@[\w.-]+\.[a-zA-Z]{2,})','[redacted]',x)
    if hasattr(x,'to_dict'):return safe(x.to_dict())
    if dataclasses.is_dataclass(x):return safe(dataclasses.asdict(x))
    if isinstance(x,(list,tuple)):return [safe(k) for k in x]
    if isinstance(x,dict):return {str(k):safe(v) for k,v in x.items() if k not in ['api_key','authorization','headers']}
    if x is None or isinstance(x,(float,int,bool)):return x
    return type(x).__name__
def snapshot():
    items={}
    for rel in ['pipeline','db','platform_layer']:
        for p in (S/rel).rglob('*.py'):
            key=str(p.relative_to(S))
            items[key]=sha(p)
            check(sha(D/'service'/key)==items[key])
    for name in ['run_analysis.py','.scamguardian/active_models.json']:
        items[name]=sha(S/name)
        check(sha(D/'service'/name)==items[name])
    for name,v in json.loads(Path('.scamguardian/active_models.json').read_bytes()).items():
        if name in ['gate','classifier','gliner']:
            for p in Path(v).iterdir():
                if p.name in ['pytorch_model.bin','adapter_model.safetensors','adapter_config.json','tokenizer.json','tokenizer_config.json','label2id.json','gliner_config.json']:
                    items[name+'/'+p.name]=sha(p)
    for p in Path('MoritzLaurer/mDeBERTa-v3-base-mnli-xnli').iterdir():
        if p.is_file():items['base/'+p.name]=sha(p)
    items['runtime_pointer']=sha(Path('.scamguardian/active_models.json'))
    items['packet']=sha(P/'packet.json')
    check(items['packet']=='4d9f4b0f16f3a6c9616fc2bac1b4f3150725fa08c6be9bd34a0d4b1cace8022c')
    check(items['base/model.safetensors']=='65af59b1ff4450b09ecbf13ca35c840dbf038b26ff8e10e5ea89ca724828ed1e')
    return items
def get_claims():
    packet=json.loads((P/'packet.json').read_bytes())
    rows=packet['claims']
    check(len(rows)==len({r['id'] for r in rows})==len({r['text'] for r in rows})==6)
    check(all(h(r['text'])==r['sha256'] and r['kind']=='edited' for r in rows))
    return rows
start=time.monotonic()
before=snapshot()
rows=get_claims()
# Local-only. No dotenv, network or paid APIs.
os.environ["PYTHON_DOTENV_DISABLED"]="1"
for key in ("ANTHROPIC_API_KEY","SERPER_API_KEY","OPENAI_API_KEY","VT_API_KEY","VIRUSTOTAL_API_KEY"):
    os.environ.pop(key,None)
net_denials=[]
def deny_net(event,args):
    if event in ("socket.connect","socket.getaddrinfo","socket.sendto","socket.gethostbyname"):
        net_denials.append(event)
        raise PermissionError("Network disabled for P53")
sys.addaudithook(deny_net)
for key in ('SCAMGUARDIAN_DATABASE_URL','DATABASE_URL'):os.environ.pop(key,None)
import torch
from pipeline import runner as r, gate, classifier, extractor, verifier as v, active_models
from platform_layer import pricing
check(Path(r.__file__).resolve()==D/'service/pipeline/runner.py')
check(torch.cuda.is_available())
meta=dict(git=subprocess.check_output(['git','-C',str(S),'rev-parse','HEAD'],text=True).strip(),
    python=platform.python_version(),packages={k:version(k) for k in ['torch','transformers','gliner','peft','tokenizers','huggingface-hub','sentence-transformers']},
    gpu=torch.cuda.get_device_name(0),cuda=torch.version.cuda,configured={k:bool(os.getenv(k)) for k in ['SERPER_API_KEY','ANTHROPIC_API_KEY']},
    files=before,script=sha(Path(__file__)),entry='pipeline.runner.ScamGuardianPipeline.analyze',limit={'serper_per_case':0,'claude_gate_per_case':0},utc=now())
print('P53 READY',now(),meta['gpu'],meta['git'],flush=True)
if sys.argv[1:]==['--check']:
    print('6 SHA-verified claims; all source files identical',meta['configured'],flush=True)
    sys.exit()
check(sys.argv[1:]==['--once'])
out=D/'run'
check(not out.exists())
torch.manual_seed(33)
with contextlib.redirect_stdout(sys.stderr):
    gate_pipe=gate._get_finetuned_gate()
    clf=classifier._get_finetuned()
    ner=extractor._get_model()
check(gate_pipe is not None and clf is not None and ner is not None)
meta['models']={}
for key,m in [('gate',gate_pipe.model),('classifier',clf['pipe'].model),('gliner',ner)]:
    meta['models'][key]=[type(m).__name__,str(next(m.parameters()).device)]
    check(next(m.parameters()).is_cuda)
# Confirm task heads were actually restored by the native PEFT loader.
from safetensors.torch import load_file
for key,m in [('gate',gate_pipe.model),('classifier',clf['pipe'].model)]:
    state=load_file(str(Path(active_models.get_active_path(key))/'adapter_model.safetensors'))
    expected={k:z for k,z in state.items() if k.endswith('classifier.weight') or k.endswith('classifier.bias')}
    actual=m.state_dict()
    meta[key+'_head_verified']={k:any(torch.equal(t.detach().cpu().float(),z.float()) for name,t in actual.items() if 'classifier' in name and z.shape==t.shape) for k,z in expected.items()}
    print('head',key,len(expected),list(meta[key+'_head_verified'].values()),flush=True)
    check(len(expected)==2 and all(meta[key+'_head_verified'].values()))
lock=threading.RLock()
events=[]
def emit(rec):
    with lock:events.append(rec)
def watch(module,name):
    original=getattr(module,name)
    @functools.wraps(original)
    def tracked(*args,**kwargs):
        t=time.monotonic()
        ev={'method':name}
        if name=='_serper_search':ev['query']=args[0] if args else kwargs.get('query')
        try:
            value=original(*args,**kwargs)
        except Exception as exc:
            ev['error']=type(exc).__name__;ev['seconds']=time.monotonic()-t;emit(ev);raise
        ev['seconds']=time.monotonic()-t
        try:
            if name=='_serper_search':
                ev['organic']=[{'url':str(x.get('link','')).split('?')[0].split('#')[0],'title':safe(x.get('title','')),'snippet':safe(x.get('snippet',''))} for x in value.get('organic',[])]
            elif name=='classify_gate':
                ev['value']={k:getattr(value,k) for k in ['bucket','confidence','source','model']}
            elif name=='detect':
                ev['report_sha']=h(json.dumps(value.to_dict(),sort_keys=True,ensure_ascii=False,default=str))
            elif name=='transcribe':ev['text_sha']=h(value.text)
            else:ev['value']=safe(value)
        except Exception as e:ev['observer_error']=type(e).__name__
        emit(ev)
        return value
    setattr(module,name,tracked)
for module,name in [(gate,'classify_gate'),(classifier,'classify'),(extractor,'extract'),(extractor,'_extract_by_gliner'),(extractor,'_extract_by_rules'),(r.text_rules,'detect_text_risk_signals'),(v,'detect_rule_signals'),(v,'_serper_search'),(v,'verify'),(r.signal_detector,'detect'),(r.stt,'transcribe')]:
    watch(module,name)
check(not any(meta["configured"].values()))
out.mkdir(mode=0o700)
write(out/'before.json',meta)
write(out/'inputs.json',rows)
print('START',now(),'6 pairs, original texts; ON=deep False, OFF=deep True',flush=True)
for idx,row in enumerate(rows,1):
    for deep in (False,True):
        events=[];counts={'serper':0,'anthropic':0}
        pipe=r.ScamGuardianPipeline(debug=False)
        tag=f"{idx:02d}"+('_OFF' if deep else '_ON')
        rec=dict(case=tag,id=row['id'],input_sha256=row['sha256'],deep=deep,utc=now())
        print('INPUT',tag,row['text'],flush=True)
        t0=time.monotonic()
        try:
            report=pipe.analyze(row['text'],skip_verification=False,use_llm=False,use_rag=False,deep=deep)
            result=report.to_dict()
            rec['report']=safe(result)
            rec['identical_report']=h(json.dumps(result,sort_keys=True,ensure_ascii=False,default=str))==next(e['report_sha'] for e in events if e['method']=='detect')
            rec['input_unchanged']=pipe.last_transcript_result.text==row['text']
            rec['status']='complete'
        except Exception as err:
            rec['status']='failed';rec['error']=type(err).__name__
        rec.update(seconds=time.monotonic()-t0,events=events,counts=counts,steps=safe(pipe.steps))
        gate_result=pipe.last_gate_result
        rec['bucket']=getattr(gate_result,'bucket',None);rec['gate_source']=getattr(gate_result,'source',None)
        rec['gate_confidence']=getattr(gate_result,'confidence',None)
        rec['profile']=gate.execution_profile(r.GATE_SCAM_ATTEMPT) if deep else (gate_result.execution_profile() if gate_result else None)
        write(out/(tag+'.json'),rec)
        print('ACTUAL',tag,rec['status'],rec['bucket'],rec['gate_source'],'entities',len(rec.get('report',{}).get('entities',[])),'Serper',counts['serper'],'signals',len(rec.get('report',{}).get('detected_signals',[])),round(rec['seconds'],3),'s',flush=True)
check(snapshot()==before)
write(out/'receipt.json',dict(utc=now(),elapsed=time.monotonic()-start,peak_gpu_bytes=torch.cuda.max_memory_allocated(),original_unchanged=True,network_blocked=net_denials,records={p.name:sha(p) for p in out.glob('*.json')}))
print('P53 END',now(),'12 calls to analyze; proof',sha(out/'receipt.json'),flush=True)
