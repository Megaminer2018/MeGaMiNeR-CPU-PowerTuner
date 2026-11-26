#!/usr/bin/env python3
"""Generate CPU-only operator-selected pool configuration, retaining compatible calibration."""
import copy, hashlib, json, os, pathlib, re, sys, tempfile, platform
from urllib.parse import urlsplit
from tuner import topology, machine_signature
from fee import RECIPIENT
from persistence import Store

def merge(a,b):
    for k,v in b.items():
        if isinstance(v,dict) and isinstance(a.get(k),dict): merge(a[k],v)
        else: a[k]=copy.deepcopy(v)
    return a

def atomic(path,data):
    path=pathlib.Path(path)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=path.name+'.')
    try:
        with os.fdopen(fd,'w') as f:
            json.dump(data,f,indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def main():
    path,wallet,worker,url,raw=sys.argv[1:]
    path=pathlib.Path(path).resolve(); path.parent.mkdir(mode=0o700,parents=True,exist_ok=True); sigpath=path.with_name('tuning-signature.json')
    if not wallet.strip() or any(c.isspace() for c in wallet) or '%' in wallet or wallet.startswith('YOUR_'): raise ValueError('Supply a resolved pool username or public payout address')
    if not worker or '%' in worker or any(c in worker for c in '\r\n'): raise ValueError('Invalid or unresolved pool password')
    url=url.strip()
    parsed=urlsplit(url if '://' in url else 'stratum+ssl://'+url)
    if parsed.scheme not in ('stratum+ssl','stratum+tcp') or not parsed.hostname or not parsed.port or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment: raise ValueError('Explicit host:port, stratum+ssl://host:port or stratum+tcp://host:port required')
    endpoint=parsed.netloc
    tls=parsed.scheme=='stratum+ssl'
    extra={}
    if raw.strip():
        try: extra=json.loads(raw)
        except json.JSONDecodeError: extra=json.loads('{'+raw+'}')
    if not isinstance(extra,dict): raise ValueError('Extra config must be a JSON object or object members')
    allowed={'cpu','randomx','retries','retry-pause','print-time','rebenchmark','autotune','developer-fee','pool-mode','algorithm','tls-fingerprint','algo-min-time','bench-algo-time'}
    if set(extra)-allowed: raise ValueError('Unsupported extra keys: '+', '.join(sorted(set(extra)-allowed)))
    for k in ('cpu','randomx'):
        if k in extra and not isinstance(extra[k],dict): raise ValueError(k+' must be an object')
    if extra.get('cpu',{}).get('enabled',True) is not True: raise ValueError('CPU must stay enabled')
    for k in ('retries','retry-pause','print-time'):
        if k in extra and (type(extra[k]) is not int or not 1<=extra[k]<=3600): raise ValueError(k+' must be an integer between 1 and 3600')
    mode=extra.pop('pool-mode','direct')
    algo=extra.pop('algorithm',None)
    fingerprint=extra.pop('tls-fingerprint',None)
    if mode not in ('direct','switch','c3'): raise ValueError('pool-mode must be direct, switch or c3')
    if algo is not None and (not isinstance(algo,str) or not re.fullmatch(r'[a-zA-Z0-9/_-]{1,40}',algo)): raise ValueError('Invalid algorithm')
    if mode=='direct' and not algo: raise ValueError('Direct pools require algorithm')
    if mode!='direct' and algo: raise ValueError('Switching mode requires algorithm unset')
    if mode=='c3' and (endpoint!='auto.c3pool.org:33333' or not tls): raise ValueError('c3 mode requires the explicitly selected validated C3 TLS endpoint')
    if fingerprint is not None and (not tls or not isinstance(fingerprint,str) or not re.fullmatch(r'[a-fA-F0-9]{64}',fingerprint)): raise ValueError('TLS fingerprint must be 64 hex digits with TLS')
    for key in ('algo-min-time','bench-algo-time'):
        if key in extra and (mode=='direct' or type(extra[key]) is not int or not 1<=extra[key]<=86400): raise ValueError(key+' requires switching mode and integer 1–86400')
    rebench=extra.pop('rebenchmark',False)
    if type(rebench) is not bool: raise ValueError('rebenchmark must be true or false')
    tune=extra.pop('autotune',True)
    if type(tune) is not bool: raise ValueError('autotune must be boolean')
    fee=extra.pop('developer-fee',{})
    if not isinstance(fee,dict) or set(fee)-{'accept'}: raise ValueError('developer-fee must contain only accept')
    consent=fee.get('accept',False)
    if type(consent) is not bool: raise ValueError('developer-fee.accept must be boolean')
    recipient=RECIPIENT
    if consent and mode!='c3': raise ValueError('Wrapper fee requires explicit c3 mode; no fee routing to other pools')
    if consent and recipient==wallet:
        print('Operator wallet is the developer recipient; fee disabled')
        consent=False
    linux=platform.system()=='Linux'
    if not linux and consent: raise ValueError('Wrapper fee unavailable outside Linux')
    if not linux: tune=False
    if mode=='c3' and '~' in worker: raise ValueError('c3 mode requires unpinned worker password')
    if mode=='switch': tune=False  # native switching only until pin protocol validated
    topo=topology() if linux else []
    binary=pathlib.Path(os.environ.get('MEGAMINER_ENGINE',str(path.with_name('xmrig.exe' if platform.system()=='Windows' else 'xmrig'))))
    engine_hash=hashlib.sha256(binary.read_bytes()).hexdigest() if binary.is_file() else 'not-installed'
    signature=hashlib.sha256(json.dumps({'version':'1.0-rc1','engine':engine_hash,'hardware':machine_signature(topo) if linux else {'platform':platform.platform(),'machine':platform.machine(),'processor':platform.processor(),'logical':os.cpu_count()},'mode':mode,'algo':algo,'calibration':{k:extra.get(k) for k in ('algo-min-time','bench-algo-time')},'autotune':tune,'cpu':extra.get('cpu',{}),'randomx':extra.get('randomx',{})},sort_keys=True).encode()).hexdigest()
    old={}; prior_sig=None
    if path.exists():
        try:
            old=json.loads(path.read_text()); assert isinstance(old,dict)
        except (ValueError,AssertionError): raise ValueError('Existing config is invalid; back it up and remove before retrying')
    if sigpath.exists():
        try: prior_sig=json.loads(sigpath.read_text()).get('signature')
        except (ValueError,AttributeError): pass
    same=prior_sig==signature and not rebench
    store=Store(path.parent,signature)
    if rebench: store.clear()
    # Preserve generated profiles and algo-perf only for unchanged tuning.
    cfg={}
    if same:
        for key in ('cpu','randomx','algo-perf'):
            if isinstance(old.get(key),dict): cfg[key]=copy.deepcopy(old[key])
    defaults={'cpu':{'enabled':True,'huge-pages':True,'hw-aes':None,'asm':True,'yield':True},'randomx':{'1gb-pages':linux,'numa':linux,'rdmsr':False,'wrmsr':False},'retries':5,'retry-pause':5,'print-time':30}
    cfg=merge(defaults,cfg); cfg=merge(cfg,extra)
    cfg.update({'autosave':True,'background':False,'opencl':{'enabled':False},'cuda':{'enabled':False},'http':{'enabled':True,'host':'127.0.0.1','port':18083,'access-token':None,'restricted':True},'pools':[{'url':endpoint,'user':wallet,'pass':worker,'algo':algo,'coin':None,'tls':tls,'tls-fingerprint':fingerprint,'enabled':True,'keepalive':True}]})
    # Store clean baseline only when tuning signature changes; preserve current user settings on every config.
    if not same or not path.with_name('baseline.json').exists():
        atomic(path.with_name('baseline.json'),cfg)
    if not rebench:
        cfg,records=store.restore(cfg)
        if records: atomic(path.with_name("profiles.json"),{"signature":signature,"algorithms":records})
    atomic(path,cfg); atomic(sigpath,{'signature':signature})
    atomic(path.with_name('wrapper.json'),{'signature':signature,'autotune':tune,'pool-mode':mode,'fee':{'accept':consent,'address':recipient if consent else ''},'reset':rebench or not same,'manual-profiles': [k for k,v in extra.get('cpu',{}).items() if isinstance(v,(list,str))], 'manual-prefetch': 'scratchpad_prefetch_mode' in extra.get('randomx',{})})
    if not same and not (tune and store.load()):
        path.with_name('profiles.json').unlink(missing_ok=True)
    print(f'MeGaMiNeR CPU PowerTuner 1.0-rc1: {len(topo)} allowed physical cores, {sum(map(len,topo))} logical CPUs; AutoTune {tune}; 2% time-based developer fee '+('ACCEPTED' if consent else 'OFF'))

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,TypeError) as e:
        print('c3xmrig config error: '+str(e),file=sys.stderr); sys.exit(1)
