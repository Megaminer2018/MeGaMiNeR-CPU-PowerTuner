#!/usr/bin/env python3
"""Experimental owner-first mining supervisor. One child, bounded trials, no BIOS changes."""
import copy, ctypes, fcntl, json, os, pathlib, signal, socket, subprocess, sys, time, urllib.request, math, re
from tuner import topology,candidate_cpus,fine_cpus,profile_for,get_profile,score
from persistence import Store,overlay_runtime
from fee import FeeClock,RECIPIENT,FEE_SECONDS,atomic
ROOT=pathlib.Path.cwd(); LOG=pathlib.Path(os.environ.get("MEGAMINER_LOG",str(ROOT / "miner.log")))
EXPECTED_POOL=None
API='http://127.0.0.1:18083/2/summary'; POLL=5; STOP=False
# All measured values are hashrate, not profit or wattage.
class Stopping(Exception): pass

def stop_signal(*_):
    global STOP
    STOP=True
for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(sig,stop_signal)

def log(msg):
    line='MeGaMiNeR 1.0-rc1: '+msg
    print(line,flush=True)
    try:
        with LOG.with_name('supervisor.log').open('a') as f: f.write(time.strftime('%Y-%m-%d %H:%M:%S')+' '+line+'\n')
    except OSError: pass
def read(name): return json.loads((ROOT/name).read_text())
def write(name,obj): atomic(ROOT/name,obj)
def sleep(sec):
    end=time.monotonic()+sec
    while time.monotonic()<end:
        if STOP: raise Stopping()
        time.sleep(min(.25,max(0,end-time.monotonic())))
def child_guard(parent):
    # Kill child even if HiveOS forcibly kills the supervisor.
    if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0: os._exit(126)
    if os.getppid()!=parent: os._exit(126)

def summary():
    try:
        with urllib.request.urlopen(API,timeout=2) as r: return json.load(r)
    except (OSError,ValueError): return {}
def rate(s):
    try:
        h=s['hashrate']['total'][0]
        if type(h) in (int,float) and math.isfinite(h) and h>0: return float(h)
    except (KeyError,IndexError,TypeError): pass
    return 0.0

def active(s,algo=None):
    return (rate(s)>0 and (not algo or s.get('algo')==algo) and s.get('connection',{}).get('pool')==EXPECTED_POOL and s.get('connection',{}).get('uptime',0)>0)

class Engine:
    def __init__(self): self.p=None; self.phase='idle'; self.deadline=float('inf')
    def start(self,cfg,phase):
        self.stop()
        if STOP: raise Stopping()
        self.phase=phase; write('phase.json',{'phase':phase})
        write('runtime.json',cfg)
        parent=os.getpid()
        self.log_offset=LOG.stat().st_size if LOG.exists() else 0
        self.p=subprocess.Popen([os.environ.get('MEGAMINER_ENGINE','./xmrig'),'--config=runtime.json','--log-file='+str(LOG)],preexec_fn=lambda:child_guard(parent))
    def alive(self): return self.p is not None and self.p.poll() is None
    def stop(self):
        if self.p is not None:
            if self.p.poll() is None:
                self.p.terminate()
                try: self.p.wait(timeout=2 if self.phase=='developer-fee' else 8)
                except subprocess.TimeoutExpired: self.p.kill(); self.p.wait()
            self.p=None
        self.phase='idle'; write('phase.json',{'phase':'idle'})
    def wait_ready(self,algo=None,timeout=240):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if not self.alive(): raise RuntimeError('miner exited during startup')
            s=summary()
            if active(s,algo): return s
            sleep(POLL)
        raise RuntimeError('no matching live hashing before deadline')

def verify_workers(engine, cfg, algo):
    expected=len(get_profile(cfg['cpu'],algo))
    with LOG.open('r',errors='replace') as f:
        # XMRig appends log; never use records from earlier processes.
        if LOG.stat().st_size>=engine.log_offset: f.seek(engine.log_offset)
        counts=re.findall(r'READY threads\s+(\d+)/(\d+)',re.sub(r'\x1b\[[0-9;]*m','',f.read()))
    if not counts or tuple(map(int,counts[-1]))!=(expected,expected):
        raise RuntimeError(f'{algo}: expected {expected} workers; live log does not confirm')
    return expected

def trial_config(base,algo,profile,prefetch):
    cfg=copy.deepcopy(base)
    # C3Pool documents worker~algorithm to request a specific algorithm.
    if cfg['pools'][0].get('algo') is None:
        cfg['pools'][0]['pass']=cfg['pools'][0]['pass'].split('~')[0]+'~'+algo
    cfg['pools'][0]['algo']=algo
    cfg['cpu'][algo]=profile
    if prefetch is not None: cfg['randomx']['scratchpad_prefetch_mode']=prefetch
    return cfg

def measure(engine,cfg,algo,seconds):
    if time.monotonic()+90+20+seconds>engine.deadline: raise RuntimeError('45-minute tuning budget reached')
    engine.start(cfg,'owner-tune')
    engine.wait_ready(algo,timeout=90)
    verify_workers(engine,cfg,algo)
    # Warmup after live work/dataset initialization, then non-overlapping-ish 10s samples.
    sleep(20)
    start_summary=summary()
    values=[]; end=time.monotonic()+seconds
    while time.monotonic()<end:
        sleep(min(10,max(0,end-time.monotonic())))
        if not engine.alive(): raise RuntimeError('benchmark child stopped')
        s=summary()
        if not active(s,algo): raise RuntimeError('pool switched or hashing stopped during benchmark')
        values.append(rate(s))
    if seconds>=300:
        try:
            good=s['results']['shares_good']-start_summary['results']['shares_good']
            total=s['results']['shares_total']-start_summary['results']['shares_total']
        except (KeyError,TypeError) as e: raise RuntimeError('finalist share counters unavailable') from e
        if good<1 or total<good or (total-good)/max(1,total)>.05: raise RuntimeError('finalist share validation failed')
    return score(values)

def manual_conflict(algo,manual):
    return bool(set(manual)&{algo,algo.split('/')[0],'*','rx/wow' if algo=='rx/arq' else algo})

def tune(engine,base,algo,wrapper):
    if manual_conflict(algo,wrapper.get('manual-profiles',[])): raise ValueError('explicit manual profile; skipped')
    if wrapper.get('pool-mode')=='c3' and not base.get('algo-perf'): raise ValueError('native calibration not yet saved')
    base=copy.deepcopy(base); base.setdefault('algo-perf',{})
    engine.deadline=time.monotonic()+2700
    native=get_profile(base['cpu'],algo)
    current=base['randomx'].get('scratchpad_prefetch_mode',1)
    candidates=[native]
    groups=topology()
    for cpus in candidate_cpus(groups):
        p=profile_for(native,cpus)
        if p not in candidates: candidates.append(p)
    log(f'tuning {algo}: {len(candidates)} owner-funded profiles; no fee during trials')
    # Always measure known configuration first, then candidates; a failed trial never overwrites it.
    rows=[]
    for p in candidates:
        try:
            v=measure(engine,trial_config(base,algo,p,None),algo,30)
            rows.append((v,p,None)); log(f'{algo}: {len(p)} workers, {v:.1f} H/s')
        except (ValueError,RuntimeError,OSError) as e:
            log('trial rejected: '+str(e))
            if p==native: raise RuntimeError('baseline trial failed') from e
    if len(rows)<2: raise RuntimeError('insufficient valid candidate measurements')
    best=max(rows,key=lambda x:x[0])
    # Optional refinement must leave sufficient time for the original A/B/A
    # and five-minute finalist (worst-case startup/warmup reserve).
    for cpus in fine_cpus(groups,len(best[1])):
        if engine.deadline-time.monotonic()<1350: break
        p=profile_for(native,cpus)
        if p in [r[1] for r in rows]: continue
        try:
            v=measure(engine,trial_config(base,algo,p,None),algo,30)
            rows.append((v,p,None)); log(f'{algo}: fine search {len(p)} workers, {v:.1f} H/s')
        except (ValueError,RuntimeError,OSError) as e: log('fine trial rejected: '+str(e))
    best=max(rows,key=lambda x:x[0])
    # Prefetch is a global RandomX setting. Test only rx/0; do not silently apply a
    # global prefetch change to switching algorithms with unvalidated performance.
    # Store experimental results separately, not applied until all RX variants validated.
    prefetch_results={}
    if algo=='rx/0' and not wrapper.get('manual-prefetch'):
        for mode in (0,1,2,3):
            if engine.deadline-time.monotonic()<1350: break
            try: prefetch_results[str(mode)]=measure(engine,trial_config(base,algo,best[1],mode),algo,30)
            except (ValueError,RuntimeError,OSError) as e: log(f'prefetch {mode} rejected: {e}')
    # A/B/A final comparison, same prefetch as baseline to isolate thread effect.
    a=measure(engine,trial_config(base,algo,native,None),algo,120)
    b=measure(engine,trial_config(base,algo,best[1],None),algo,120)
    a2=measure(engine,trial_config(base,algo,native,None),algo,120)
    if abs(a-a2)/max(a,a2)>.10: raise RuntimeError('baseline drift >10%; no change')
    ref=(a+a2)/2
    result=copy.deepcopy(base)
    selected=native; final=ref
    if best[1]!=native and b>ref*1.03:
        final=measure(engine,trial_config(base,algo,best[1],None),algo,300)
        if final<ref*1.03 or final<b*.90: raise RuntimeError('finalist failed five-minute validation')
        result['cpu'][algo]=best[1]; result['algo-perf'][algo]=final; selected=best[1]
    # A global setting is safe to apply only after validating the other potentially
    # affected algorithm variants. A pool that refuses a variant leaves it unchanged.
    applied_prefetch=None
    if prefetch_results and str(current) in prefetch_results:
        mode=int(max(prefetch_results,key=prefetch_results.get))
        if mode!=current and prefetch_results[str(mode)]>prefetch_results[str(current)]*1.03:
            try:
                before=measure(engine,trial_config(result,algo,selected,current),algo,120)
                after=measure(engine,trial_config(result,algo,selected,mode),algo,120)
                again=measure(engine,trial_config(result,algo,selected,current),algo,120)
                ref_mode=(before+again)/2
                if abs(before-again)/max(before,again)>.10 or after<ref_mode*1.03: raise RuntimeError('prefetch A/B/A not conclusive')
                updates={}
                variants=[k for k,v in result['algo-perf'].items() if k!=algo and (k.startswith('rx/') or k in ('panthera','flex')) and isinstance(v,(int,float)) and v>0]
                for variant in variants:
                    p=get_profile(result['cpu'],variant)
                    baseline_v=measure(engine,trial_config(result,variant,p,current),variant,30)
                    candidate_v=measure(engine,trial_config(result,variant,p,mode),variant,30)
                    if candidate_v<baseline_v: raise RuntimeError('prefetch regression on '+variant)
                    updates[variant]=candidate_v
                confirmed=measure(engine,trial_config(result,algo,selected,mode),algo,300)
                if confirmed<ref_mode*1.03 or confirmed<after*.90: raise RuntimeError('prefetch final validation failed')
                result['randomx']['scratchpad_prefetch_mode']=mode
                result['algo-perf'].update(updates); result['algo-perf'][algo]=confirmed
                final=confirmed; applied_prefetch=mode
            except (RuntimeError,ValueError,OSError) as e: log('global prefetch unchanged: '+str(e))
    result['cpu'][algo]=copy.deepcopy(selected)
    log(f'{algo} selected {len(selected)} workers; baseline {ref:.1f}, validated {final:.1f} H/s')
    if prefetch_results: log('prefetch trials: '+json.dumps(prefetch_results)+'; applied: '+str(applied_prefetch))
    return result,{'baseline_hs':ref,'validated_hs':final,'workers':len(selected),'prefetch_trials':prefetch_results,'applied_prefetch':applied_prefetch,'profile':copy.deepcopy(selected),'status':'validated'}

def diagnostics(s):
    log('huge pages '+str(s.get('hugepages','unknown'))+'; CPU MSR preset '+str(s.get('cpu',{}).get('msr','unknown'))+' (preset is not proof of application)')
    try:
        with LOG.open('rb') as f:
            f.seek(max(0,LOG.stat().st_size-65536)); lines=f.read().decode(errors='replace').splitlines()
        matches=[x for x in lines if 'msr' in x.lower() and any(k in x.lower() for k in ('register','preset','fail','error','applied'))]
        if matches: log('recent MSR log: '+matches[-1])
        else: log('MSR application unconfirmed; inspect startup log')
    except OSError: log('MSR log unavailable')

def run():
    global EXPECTED_POOL
    os.umask(0o077)
    LOG.parent.mkdir(parents=True,exist_ok=True)
    # Single managed instance; never terminate any other miner or take its API.
    lock=open('/run/lock/megaminer-powertuner.lock' if ROOT==pathlib.Path('/hive/miners/custom/megaminer-powertuner') else ROOT/'supervisor.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    with socket.socket() as check:
        check.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); check.bind(('127.0.0.1',18083))
    wrapper=read('wrapper.json'); base=read('config.json'); original=copy.deepcopy(base)
    try:
        clean=read('baseline.json')
        for k in ('cpu','randomx','algo-perf'): original.pop(k,None)
        for k in ('cpu','randomx','algo-perf'):
            if k in clean: original[k]=copy.deepcopy(clean[k])
    except (OSError,ValueError,KeyError,TypeError): original=copy.deepcopy(base)
    EXPECTED_POOL=base['pools'][0]['url']
    owner=base['pools'][0]['user']; opt=wrapper.get('fee',{}).get('accept') is True and wrapper.get('fee',{}).get('address')==RECIPIENT and owner!=RECIPIENT and wrapper.get('pool-mode')=='c3' and EXPECTED_POOL=='auto.c3pool.org:33333'
    log('2% developer time fee '+('ACCEPTED — '+RECIPIENT if opt else 'OFF (not accepted)'))
    fee=None
    if opt:
        try:
            state=pathlib.Path('/var/lib/megaminer-powertuner') if ROOT==pathlib.Path('/hive/miners/custom/megaminer-powertuner') else ROOT; state.mkdir(mode=0o700,parents=True,exist_ok=True)
            fee=FeeClock(state/'fee-clock.json',owner)
        except (ValueError,OSError) as e: log('fee disabled: ledger unavailable: '+str(e))
    store=Store(ROOT,wrapper['signature'])
    base,records=store.restore(base)
    if records: log('restored validated tuning state')
    write('config.json',base)
    engine=Engine(); pending_recovery=0; last=time.monotonic(); previous_active=False; saved_at=last; last_tune=float('-inf'); failures=0; recoveries=[]
    try:
        engine.start(base,'owner')
        while not STOP:
            try:
                s=engine.wait_ready(timeout=300)
            except RuntimeError as e:
                failures+=1; recoveries=[x for x in recoveries if time.monotonic()-x<600]; recoveries.append(time.monotonic()); log(f'owner recovery {failures}: {e}')
                if failures>=4 or len(recoveries)>=4: raise
                # Retry the last validated configuration first. Only roll back after
                # repeated readiness failures, and mark all applied profiles accurately.
                pending_recovery+=1
                if pending_recovery>=2:
                    for rec in records.values(): rec['status']='rolled back'; rec['reason']=str(e)
                    base=copy.deepcopy(original); wrapper['autotune']=False
                    store.save(base,records); write('config.json',base)
                engine.start(base,'owner'); sleep(10); continue
            diagnostics(s); failures=0
            # Capture native engine calibration; only from owner auto connection.
            try:
                runtime=read('runtime.json')
                if runtime['pools'][0]['user']==owner and runtime['pools'][0]['pass']==base['pools'][0]['pass']:
                    base=overlay_runtime(base,runtime,records)
                    write('config.json',base); store.save(base,records)
            except (OSError,ValueError,KeyError,TypeError): pass
            # Native autosave may have changed runtime.json. Verify actual log
            # worker count for the selected algorithm before claiming application.
            algo=s.get('algo'); rec=records.get(algo,{})
            if rec.get('status') in ('validated','applied'):
                try:
                    workers=verify_workers(engine,base,algo)
                    rec['status']='applied'; store.save(base,records)
                    log(f'production verified: {algo}, {workers} workers')
                except (RuntimeError,OSError,ValueError) as e:
                    pending_recovery+=1; log('production verification failed: '+str(e))
                    if pending_recovery>=2:
                        for item in records.values(): item['status']='rolled back'; item['reason']=str(e)
                        base=copy.deepcopy(original); wrapper['autotune']=False; store.save(base,records); write('config.json',base)
                    engine.start(base,'owner'); continue
            pending_recovery=0
            transitioned=False
            stable_since=time.monotonic(); stable_algo=s.get('algo'); previous_active=False; last=time.monotonic(); last_good=last
            verified_algo=s.get("algo"); checkpoint=time.monotonic()
            while engine.alive() and not STOP:
                sleep(POLL); now=time.monotonic(); s=summary(); good=active(s)
                if fee is not None and good and previous_active:
                    fee.accrue(now-last)
                    if now-saved_at>=30:
                        try: fee.save(); saved_at=now
                        except OSError as e: log('fee disabled: ledger write failed: '+str(e)); fee=None
                last=now; previous_active=good
                if not good or s.get('algo')!=stable_algo: stable_algo=s.get('algo'); stable_since=now
                if not good:
                    if now-last_good>300: break
                    continue
                last_good=now
                if now-checkpoint>=30:
                    try:
                        runtime=read('runtime.json')
                        if runtime.get('pools')==base.get('pools') or (runtime['pools'][0]['user']==owner and runtime['pools'][0]['pass']==base['pools'][0]['pass'] and runtime['pools'][0]['url']==EXPECTED_POOL):
                            base=overlay_runtime(base,runtime,records); write('config.json',base); store.save(base,records)
                    except (OSError,ValueError,KeyError,TypeError): pass
                    checkpoint=now
                if stable_algo!=verified_algo and now-stable_since>=30:
                    rec=records.get(stable_algo,{})
                    if rec.get('status') in ('validated','applied'):
                        try:
                            workers=verify_workers(engine,base,stable_algo)
                            rec['status']='applied'; store.save(base,records)
                            log(f'production switch verified: {stable_algo}, {workers} workers')
                        except (RuntimeError,OSError,ValueError) as e:
                            log('switch verification failed: '+str(e))
                            rec['status']='rolled back'; rec['reason']=str(e)
                            base['cpu'].pop(stable_algo,None)
                            base.get('algo-perf',{}).pop(stable_algo,None)
                            store.save(base,records); write('config.json',base)
                            engine.start(base,'owner'); transitioned=True; break
                    verified_algo=stable_algo
                # Fee session is bounded including startup. No catching up after a failed attempt.
                if fee is not None and fee.due():
                    try:
                        if read('wrapper.json').get('fee',{})!={'accept':True,'address':RECIPIENT} or read('config.json')['pools'][0]['user']!=owner: fee=None; continue
                        fee.debit()
                    except (OSError,ValueError,KeyError,TypeError) as e: log('fee disabled: '+str(e)); fee=None; continue
                    dev=copy.deepcopy(base); dev['pools'][0]['user']=RECIPIENT; dev['pools'][0]['pass']='MeGaMiNeR2018-devfee'; dev['pools'][0]['algo']=None
                    start=time.monotonic(); log('developer session starting; maximum 120 seconds including reconnect')
                    try:
                        engine.start(dev,'developer-fee')
                        ready=engine.wait_ready(timeout=45)
                        log('developer connection ready; credited payout not verified')
                        end=start+FEE_SECONDS-3
                        while engine.alive() and time.monotonic()<end:
                            sleep(min(5,max(0,end-time.monotonic())))
                            if read('wrapper.json').get('fee',{}).get('accept') is not True or read('config.json')['pools'][0]['user']!=owner or not active(summary()): break
                    except (RuntimeError,OSError,ValueError,KeyError,TypeError) as e: log('developer session failed; no retry: '+str(e))
                    finally:
                        engine.stop()
                    log('returning to operator account'); engine.start(base,'owner'); transitioned=True; break
                # Tune one newly observed CPU algorithm at a time; no forced rotation.
                algo=s.get('algo')
                if wrapper.get('autotune') and isinstance(algo,str) and (wrapper.get('pool-mode')=='direct' or algo in base.get('algo-perf',{})) and algo not in records and now-stable_since>=60 and now-last_tune>=1800:
                    last_tune=now; previous=copy.deepcopy(base)
                    try:
                        base,record=tune(engine,base,algo,wrapper); records[algo]=record
                        write('config.json',base)
                    except (RuntimeError,ValueError,OSError) as e:
                        log('tuning reverted: '+str(e)); base=previous; records[algo]={'status':'rolled back','reason':str(e)}; write('config.json',base)
                    store.save(base,records)
                    last_tune=time.monotonic(); engine.deadline=float('inf'); engine.start(base,'owner'); transitioned=True; break
            else: pass
            if transitioned: continue  # intentional restart; wait_ready handles startup
            if not STOP:
                recoveries=[x for x in recoveries if time.monotonic()-x<600]; recoveries.append(time.monotonic())
                if len(recoveries)>=4: raise RuntimeError('recovery limit reached; inspect log')
                log('owner connection stalled or child stopped; retrying last validated configuration'); engine.start(base,'owner')
    finally:
        engine.stop()
        if fee is not None:
            try: fee.save()
            except OSError: pass
        lock.close()

if __name__=='__main__':
    try: run()
    except Stopping: pass
    except (OSError,RuntimeError,ValueError,KeyError,TypeError) as e: log('fatal: '+str(e)); sys.exit(1)
