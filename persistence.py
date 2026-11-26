"""Keep validated tuning state separate from wallet, pool and runtime config."""
import copy, json, pathlib, os
from fee import atomic
from tuner import get_profile

PRODUCTION=pathlib.Path('/hive/miners/custom/megaminer-powertuner')
def state_dir(root):
    root=pathlib.Path(root).resolve()
    path=pathlib.Path('/var/lib/megaminer-powertuner/optimization') if root==PRODUCTION else root/'optimization'
    path.mkdir(mode=0o700,parents=True,exist_ok=True)
    return path

class Store:
    def __init__(self,root,signature):
        self.root=pathlib.Path(root); self.path=state_dir(root)/'validated.json'; self.signature=signature
    def load(self):
        try:
            data=json.loads(self.path.read_text())
            if data['signature']==self.signature and isinstance(data['records'],dict) and isinstance(data['settings'],dict): return data
        except (OSError,ValueError,TypeError,KeyError): pass
        return None
    def clear(self): self.path.unlink(missing_ok=True)
    def save(self,cfg,records):
        # Never persist pool credentials, wallet, fee consent, or API settings here.
        settings={k:copy.deepcopy(cfg[k]) for k in ('cpu','randomx','algo-perf') if isinstance(cfg.get(k),dict)}
        atomic(self.path,{'signature':self.signature,'settings':settings,'records':records})
        atomic(self.root/'profiles.json',{'signature':self.signature,'algorithms':records})
        atomic(self.root/'optimized.json',settings)
    def restore(self,base):
        saved=self.load()
        cfg=copy.deepcopy(base)
        if not saved: return cfg,{}
        cfg.update(copy.deepcopy(saved['settings']))
        return cfg,copy.deepcopy(saved['records'])

def overlay_runtime(base,runtime,records):
    """Accept native calibration, but never replace validated exact profiles."""
    out=copy.deepcopy(base)
    for k in ('cpu','randomx','algo-perf'):
        if isinstance(runtime.get(k),dict): out[k]=copy.deepcopy(runtime[k])
    for algo,rec in records.items():
        if rec.get('status') in ('validated','applied') and isinstance(rec.get('profile'),list):
            out.setdefault('cpu',{})[algo]=copy.deepcopy(rec['profile'])
            if algo in base.get('algo-perf',{}): out.setdefault('algo-perf',{})[algo]=base['algo-perf'][algo]
    if any(rec.get('applied_prefetch') is not None and rec.get('status') in ('validated','applied') for rec in records.values()):
        out.setdefault('randomx',{})['scratchpad_prefetch_mode']=base['randomx']['scratchpad_prefetch_mode']
    return out
