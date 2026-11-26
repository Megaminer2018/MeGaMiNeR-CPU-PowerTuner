"""Topology and robust benchmark helpers; no hardware/BIOS changes."""
import os, pathlib, hashlib, json, math, statistics, subprocess
from autocore import parse_list
ROOT=pathlib.Path('/sys/devices/system/cpu')
def valid_address(s):
    import re
    return isinstance(s,str) and bool(re.fullmatch(r'[48][123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz]{94}|4[123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz]{105}',s))
def topology(root=ROOT, allowed=None):
    allowed=set(os.sched_getaffinity(0) if allowed is None else allowed)
    groups={}
    for c in sorted(allowed):
        p=root/f'cpu{c}'
        g=tuple(sorted(parse_list((p/'topology/thread_siblings_list').read_text()) & allowed))
        if c not in g: raise ValueError('Inconsistent CPU siblings')
        groups[c]=g
    if not groups or any(groups.get(x)!=g for g in groups.values() for x in g): raise ValueError('Invalid CPU topology')
    buckets={}
    for g in sorted(set(groups.values())):
        p=root/f'cpu{g[0]}'
        nodes=sorted(p.glob('node[0-9]*'))
        node=int(nodes[0].name[4:]) if nodes else -1
        l3=()
        for idx in sorted((p/'cache').glob('index*')):
            try:
                if (idx/'level').read_text().strip()=='3': l3=tuple(sorted(parse_list((idx/'shared_cpu_list').read_text()) & allowed)); break
            except OSError: continue
        buckets.setdefault((node,l3),[]).append(g)
    # Interleave cache domains, each with its own NUMA node; no sequential CPU-ID assumption.
    ordered=[]
    while any(buckets.values()):
        for key in sorted(buckets):
            if buckets[key]: ordered.append(buckets[key].pop(0))
    return ordered

def machine_signature(groups):
    vals={'groups':groups}
    for name in ('/proc/cpuinfo','/sys/devices/system/cpu/online','/proc/meminfo'):
        try:
            lines=pathlib.Path(name).read_text().splitlines()
            if name.endswith('cpuinfo'): lines=[x for x in lines if x.split(':')[0].strip() in ('model name','microcode','cpu family','model','stepping')][:5]
            if name.endswith('meminfo'): lines=[x for x in lines if x.startswith('MemTotal:')]
            vals[name]=lines
        except OSError: pass
    # Fingerprint actual cache sharing and NUMA layout, not just CPU count.
    for g in groups:
        p=ROOT/f'cpu{g[0]}'
        vals[str(g[0])]={'nodes':sorted(x.name for x in p.glob('node[0-9]*')),'l3':[]}
        for idx in (p/'cache').glob('index*'):
            try:
                if (idx/'level').read_text().strip()=='3': vals[str(g[0])]['l3'].append([(idx/'shared_cpu_list').read_text().strip(),(idx/'size').read_text().strip()])
            except OSError: pass
    for node in sorted(pathlib.Path('/sys/devices/system/node').glob('node[0-9]*')):
        try: vals[node.name]=[x for x in (node/'meminfo').read_text().splitlines() if 'MemTotal:' in x]
        except OSError: pass
    try:
        d=subprocess.run(['dmidecode','-t','17'],capture_output=True,text=True,timeout=5,check=True)
        vals['memory_slots']=[x.strip() for x in d.stdout.splitlines() if x.strip().startswith(('Size:', 'Locator:', 'Bank Locator:', 'Configured Memory Speed:', 'Speed:'))]
    except (OSError,subprocess.SubprocessError): pass
    return vals

def candidate_cpus(groups):
    primary=[g[0] for g in groups]; secondary=[c for g in groups for c in g[1:]]
    n=len(primary); lists=[primary[:max(1,math.ceil(n*f))] for f in (.25,.5,.75,1)]
    lists += [primary+secondary[:math.ceil(len(secondary)/2)],primary+secondary]
    return list(dict.fromkeys(tuple(x) for x in lists))

def profile_for(template, cpus):
    # Retain native engine intensity for CN/GhostRider instead of imposing arbitrary values.
    if not isinstance(template,list) or not template: raise ValueError('Missing native CPU profile')
    if all(type(x) is int for x in template): return list(cpus)
    if all(isinstance(x,list) and len(x)==2 and type(x[0]) is int and x[0]>0 for x in template):
        intensities={x[0] for x in template}
        if len(intensities)!=1: raise ValueError('Mixed native intensities: leave algorithm unchanged')
        return [[template[0][0],c] for c in cpus]
    raise ValueError('Unsupported profile shape')

def get_profile(cpu,algo):
    family=algo.split('/')[0]; keys=[algo,family,'*']
    for key in keys:
        if key not in cpu: continue
        seen=set(); val=cpu[key]
        while isinstance(val,str):
            if val in seen: raise ValueError('Circular profile alias')
            seen.add(val); val=cpu.get(val)
        if isinstance(val,list) and val: return val
        raise ValueError('Disabled or missing profile')
    raise ValueError('No native profile')

def score(samples):
    if len(samples)<3 or any(not isinstance(x,(float,int)) or not math.isfinite(x) or x<=0 for x in samples): raise ValueError('Insufficient stable samples')
    med=statistics.median(samples)
    if (max(samples)-min(samples))/med > .20: raise ValueError('Unstable benchmark (>20% spread)')
    return med


def fine_cpus(groups, winner):
    """Bounded refinement, retaining interleaving of cache/NUMA domains."""
    primary=[g[0] for g in groups]; secondary=[c for g in groups for c in g[1:]]
    ordered=primary+secondary
    # Two nearest candidates at ~1/8 physical cores (6 or 12 typical).
    step=max(1,round(len(primary)/8))
    return [tuple(ordered[:n]) for n in sorted({max(1,winner-step),min(len(ordered),winner+step)}-{winner})]
