#!/usr/bin/env python3
"""Explicit, operator-run installation/configuration and launcher. No downloads."""
import argparse, hashlib, json, os, pathlib, platform, subprocess, sys
from fee import atomic
HERE=pathlib.Path(__file__).resolve().parent

def state_default():
    home=pathlib.Path.home(); osname=platform.system()
    if osname=='Windows': return pathlib.Path(os.environ.get('LOCALAPPDATA',home/'AppData/Local'))/'MeGaMiNeR'/'CPUPowerTuner'
    if osname=='Darwin': return home/'Library/Application Support/MeGaMiNeR/CPUPowerTuner'
    return pathlib.Path(os.environ.get('XDG_STATE_HOME',home/'.local/state'))/'megaminer-powertuner'

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--state-dir',type=pathlib.Path,default=state_default()); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('setup'); a.add_argument('--engine',type=pathlib.Path,required=True); a.add_argument('--sha256',required=True,help='Independently verified engine executable SHA-256'); a.add_argument('--pool',required=True); a.add_argument('--wallet',required=True); a.add_argument('--password',default='x'); a.add_argument('--extra',type=pathlib.Path,required=True,help='JSON file with pool-mode and algorithm (for direct)')
    sub.add_parser('run'); sub.add_parser('paths')
    args=p.parse_args(); state=args.state_dir.expanduser().resolve(); os.umask(0o077); state.mkdir(mode=0o700,parents=True,exist_ok=True)
    if args.cmd=='paths': print(state); return
    if args.cmd=='setup':
        engine=args.engine.expanduser().resolve(strict=True); sha=digest(engine)
        if sha.lower()!=args.sha256.lower(): raise ValueError('Engine checksum mismatch; refusing setup')
        extra=json.loads(args.extra.read_text())
        if platform.system()!='Linux' and extra.get('developer-fee',{}).get('accept'): raise ValueError('Wrapper fee unavailable on native-only platforms')
        env={**os.environ,'MEGAMINER_ENGINE':str(engine)}
        subprocess.run([sys.executable,str(HERE/'configure.py'),str(state/'config.json'),args.wallet,args.password,args.pool,json.dumps(extra)],env=env,check=True)
        atomic(state/'installation.json',{'engine':str(engine),'sha256':sha}); print('Configured. Run with the same state directory.'); return
    info=json.loads((state/'installation.json').read_text()); engine=pathlib.Path(info['engine']); sha=digest(engine)
    if sha!=info['sha256']: raise ValueError('Engine changed; verify and repeat setup')
    if platform.system()=='Linux':
        env={**os.environ,'MEGAMINER_ENGINE':str(engine),'MEGAMINER_LOG':str(state/'miner.log')}
        os.chdir(state); os.execve(sys.executable,[sys.executable,'-u',str(HERE/'supervise.py')],env)
    # Native engine only on platforms where exact affinity / recovery not yet validated.
    print('Native-only mode: XMRig autosaves its own config; wrapper AutoTune and fee unavailable.',flush=True)
    subprocess.run([str(engine),'--config='+str(state/'config.json'),'--log-file='+str(state/'miner.log')],cwd=state,check=True)

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError) as e: print('PowerTuner: '+str(e),file=sys.stderr); sys.exit(1)
