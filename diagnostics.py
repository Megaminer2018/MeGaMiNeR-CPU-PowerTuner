#!/usr/bin/env python3
"""Read-only topology and opt-in local diagnostic workloads. No wallet or pool access."""
import argparse, json, os, pathlib, shutil, subprocess, tempfile, sys
from tuner import topology, machine_signature, get_profile

HERE=pathlib.Path(__file__).resolve().parent

def domains():
    groups=topology(); nodes={}
    for g in groups:
        p=pathlib.Path('/sys/devices/system/cpu')/f'cpu{g[0]}'
        matches=sorted(p.glob('node[0-9]*'))
        node=matches[0].name if matches else 'unknown'
        nodes.setdefault(node,[]).append(g[0])
    return groups,nodes

def quiet_cpu():
    # Refuse to run CPU-intensive diagnostics alongside known CPU mining engines.
    # Does not stop any processes or prevent a new process from starting later.
    for p in pathlib.Path('/proc').glob('[0-9]*/comm'):
        try:
            if p.read_text().strip().lower() in ('xmrig','xmrig-c3','cpuminer','cpuminer-gr','mo-miner','qubic','qiner'):
                raise SystemExit('Stop the CPU miner normally before running workload diagnostics. Leave GPU mining alone.')
        except OSError: pass

def memory(nodes):
    quiet_cpu()
    if not shutil.which('cc'): raise SystemExit('Optional memory test needs a local C compiler (cc). No automatic installation.')
    with tempfile.TemporaryDirectory() as tmp:
        binary=pathlib.Path(tmp)/'memprobe'
        subprocess.run(['cc','-O2','-std=c11',str(HERE/'memprobe.c'),'-o',str(binary)],check=True,timeout=30)
        for name,cpus in nodes.items():
            print(f'{name}: first-touch on CPU {cpus[0]} (single-core; memory placement not independently verified)',flush=True)
            subprocess.run([str(binary)],check=True,timeout=60,preexec_fn=lambda:os.sched_setaffinity(0,{cpus[0]}))

def compare(args,nodes):
    quiet_cpu()
    cfg=json.loads((HERE/'config.json').read_text()); original=get_profile(cfg['cpu'],'rx/0')
    if not all(type(x) is int for x in original): raise SystemExit('Expected simple RandomX CPU affinities')
    # Use the same local offline job on each operator-provided binary. No pool,
    # payout address, automatic download, or public benchmark submission.
    paths=[pathlib.Path(x).resolve(strict=True) for x in (args.engine,args.control)]
    with tempfile.TemporaryDirectory() as tmp:
        path=pathlib.Path(tmp)/'bench.json'
        profile=original
        if args.node:
            if args.node not in nodes: raise SystemExit('Unknown NUMA node')
            profile=nodes[args.node]
        for numa in ([True,False] if args.numa_compare else [cfg.get('randomx',{}).get('numa',True)]):
            data={'autosave':False,'background':False,'cpu':{**{k:v for k,v in cfg['cpu'].items() if k in ('huge-pages','huge-pages-jit','hw-aes','asm','yield','memory-pool')},'enabled':True,'rx':profile,'rx/0':profile},'randomx':{**cfg.get('randomx',{}),'numa':numa},'opencl':False,'cuda':False,'http':{'enabled':False},'pools':[]}
            path.write_text(json.dumps(data)); path.chmod(0o600)
            for engine in paths:
                print(f'Offline rx/0 1M hashes: {engine}, {len(profile)} workers, NUMA={numa}. Compare validated output/checksum.',flush=True)
                # Not a production replacement. Each engine must support explicit rx/0 benchmark.
                subprocess.run([str(engine),'-c',str(path),'--bench=1M','-a','rx/0'],cwd=tmp,check=True,timeout=1200)

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command')
    sub.add_parser('topology'); sub.add_parser('memory'); b=sub.add_parser('compare'); b.add_argument('--engine',required=True); b.add_argument('--control',required=True); b.add_argument('--node'); b.add_argument('--numa-compare',action='store_true')
    args=parser.parse_args(); groups,nodes=domains()
    if args.command in (None,'topology'): print(json.dumps({'physical_cores':len(groups),'logical_cpus':sum(map(len,groups)),'numa_physical_cpus':nodes,'hardware':machine_signature(groups)},indent=2))
    elif args.command=='memory': memory(nodes)
    else: compare(args,nodes)
if __name__=='__main__': main()
