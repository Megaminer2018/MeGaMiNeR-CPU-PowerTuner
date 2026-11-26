"""Disclosed opt-in developer time allocation. Never redirect funds by default."""
import hashlib, json, os, pathlib, tempfile
RECIPIENT='84wdNeWMzwxhEjNwixqwUuVVuqDHjpaLnKtCA4wGw6WZZnMD2T9nokCcAxXHoidLsrUMEtJPYvuqVSf5oBZpLVk9F3G7DtU'
OWNER_SECONDS=5880.0
FEE_SECONDS=120.0

def atomic(path,data):
    path=pathlib.Path(path)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=path.name+'.')
    try:
        with os.fdopen(fd,'w') as f:
            json.dump(data,f,indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

class FeeClock:
    def __init__(self,path,owner):
        self.path=pathlib.Path(path); self.key=hashlib.sha256(owner.encode()).hexdigest(); self.credit=0.0
        if self.path.exists():
            obj=json.loads(self.path.read_text())
            if obj.get('owner')==self.key:
                value=float(obj.get('credit',0))
                if not 0<=value<=OWNER_SECONDS: raise ValueError('invalid fee ledger')
                self.credit=value
    def save(self): atomic(self.path,{'owner':self.key,'credit':self.credit})
    def accrue(self,seconds):
        # No catch-up for offline time or long sampling gaps.
        self.credit=min(OWNER_SECONDS,self.credit+max(0,min(15,seconds)))
    def due(self): return self.credit>=OWNER_SECONDS
    def debit(self):
        if not self.due(): raise ValueError('Fee interval not earned')
        self.credit=0.0; self.save()  # persist before starting fee; no repeat on crash
