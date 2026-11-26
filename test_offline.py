"""Offline tests only. No miner binary, network or real payment is used."""
import copy,json,pathlib,subprocess,sys,tempfile,unittest
from unittest.mock import patch
import fee,tuner,supervise
HERE=pathlib.Path(__file__).resolve().parent
OWNER='48edfHu7V9Z84YzzMa6fUueoELZ9ZRXq9VetWzYGzKt52XU5xvqgzYnDK9URnRoJMk1j8nLwEVsaSWJ4fhdUyZijBGUicoD'
class Test(unittest.TestCase):
    def test_topology(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            for i in range(192):
                p=root/f'cpu{i}'; (p/'topology').mkdir(parents=True); (p/'topology/thread_siblings_list').write_text(f'{i%96},{i%96+96}'); (p/f'node{(i%96)//24}').mkdir(); c=p/'cache/index3'; c.mkdir(parents=True); (c/'level').write_text('3'); start=i%96//8*8; (c/'shared_cpu_list').write_text(f'{start}-{start+7},{start+96}-{start+103}')
            g=tuner.topology(root,set(range(192))); self.assertEqual(len(g),96); self.assertEqual(len(tuner.candidate_cpus(g)[0]),24); self.assertEqual([len(x) for x in tuner.candidate_cpus(g)],[24,48,72,96,144,192]); self.assertEqual(len({c for group in g for c in group}),192)
            self.assertEqual(len(tuner.topology(root,{0,96,97,98})),3)
    def test_fee_clock(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'fee.json'; f=fee.FeeClock(p,OWNER)
            f.accrue(50000); self.assertEqual(f.credit,15)
            for _ in range(391): f.accrue(15)
            self.assertTrue(f.due()); f.save(); f=fee.FeeClock(p,OWNER); self.assertTrue(f.due()); f.debit(); self.assertEqual(fee.FeeClock(p,OWNER).credit,0); self.assertFalse(fee.FeeClock(p,'other-owner').due()); self.assertRaises(ValueError,f.debit)
    def test_config(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'config.json'
            def config(raw,owner=OWNER):
                return subprocess.run([sys.executable,str(HERE/'configure.py'),str(p),owner,'test','auto.c3pool.org:33333',json.dumps({'pool-mode':'c3',**(json.loads('{'+raw+'}') if raw else {})})],capture_output=True,text=True)
            r=config(''); self.assertEqual(r.returncode,0,r.stderr); w=json.loads(p.with_name('wrapper.json').read_text()); self.assertFalse(w['fee']['accept']); cfg=json.loads(p.read_text()); self.assertEqual(cfg['pools'][0]['user'],OWNER); self.assertIsNone(cfg['pools'][0]['algo']); self.assertFalse(cfg['cuda']['enabled'])
            cfg['algo-perf']={'rx/0':100}; p.write_text(json.dumps(cfg)); r=config('"developer-fee":{"accept":true}'); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(json.loads(p.read_text())['algo-perf']['rx/0'],100); self.assertEqual(json.loads(p.with_name('wrapper.json').read_text())['fee']['address'],fee.RECIPIENT)
            self.assertNotEqual(config('"developer-fee":{"accept":true,"address":"x"}').returncode,0)
            self.assertNotEqual(config('"pools":[]').returncode,0)
            r=config('"developer-fee":{"accept":true}',fee.RECIPIENT); self.assertEqual(r.returncode,0,r.stderr); self.assertFalse(json.loads(p.with_name('wrapper.json').read_text())['fee']['accept'])
            r=config('"cpu":{"memory-pool":-1}'); self.assertEqual(r.returncode,0,r.stderr); self.assertNotIn('algo-perf',json.loads(p.read_text()))
    def test_profiles(self):
        self.assertEqual(tuner.get_profile({'rx':[0,1],'rx/arq':'rx/wow','rx/wow':[2,3]},'rx/arq'),[2,3]); self.assertEqual(tuner.profile_for([[8,0],[8,1]],[3]),[[8,3]]); self.assertEqual(tuner.score([100,99,101]),100); self.assertRaises(ValueError,tuner.score,[100,50,100])
    def test_tune(self):
        base={'cpu':{'rx':[0,1,2,3]},'randomx':{},'algo-perf':{'rx/0':100},'pools':[{'user':OWNER,'pass':'test','algo':None}]}; original=copy.deepcopy(base)
        class E: pass
        def measure(e,cfg,algo,seconds):
            self.assertEqual(cfg['pools'][0]['user'],OWNER); self.assertEqual(cfg['pools'][0]['pass'],'test~'+algo); return {1:70,2:180,3:120,4:100}[len(cfg['cpu'][algo])]
        with patch.object(supervise,'topology',return_value=[(0,2),(1,3)]),patch.object(supervise,'measure',side_effect=measure):
            out,record=supervise.tune(E(),base,'rx/0',{'manual-prefetch':True}); self.assertEqual(out['cpu']['rx/0'],[0,1]); self.assertEqual(out['algo-perf']['rx/0'],180); self.assertEqual(out['pools'][0]['pass'],'test'); self.assertEqual(base,original); self.assertEqual(record['workers'],2)
        with patch.object(supervise,'measure',side_effect=RuntimeError('simulated failure')),patch.object(supervise,'topology',return_value=[(0,2),(1,3)]):
            self.assertRaises(RuntimeError,supervise.tune,E(),base,'rx/0',{}); self.assertEqual(base,original)
    def test_trial_and_api(self):
        base={'cpu':{},'randomx':{},'pools':[{'user':OWNER,'pass':'test','algo':None}]}; cfg=supervise.trial_config(base,'rx/0',[1,3],2); self.assertEqual(cfg['pools'][0]['user'],OWNER); self.assertIsNone(base['pools'][0]['algo']); self.assertEqual(cfg['randomx']['scratchpad_prefetch_mode'],2); self.assertEqual(supervise.rate({'hashrate':{'total':[9.0,None]}}),9); self.assertEqual(supervise.rate({}),0)
if __name__=='__main__': unittest.main(verbosity=2)
