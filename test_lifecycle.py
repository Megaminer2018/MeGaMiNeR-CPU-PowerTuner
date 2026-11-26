"""Supervisor lifecycle simulations. No binaries, network or payments."""
import copy,json,pathlib,tempfile,unittest
from unittest.mock import patch,MagicMock
import supervise as s
from persistence import Store,overlay_runtime
from fee import RECIPIENT
from tuner import fine_cpus
from test_offline import OWNER

BASE={'cpu':{'rx':[0,1,2,3]},'randomx':{'scratchpad_prefetch_mode':1},'algo-perf':{'rx/0':100},'pools':[{'user':OWNER,'pass':'test','algo':None,'url':'auto.c3pool.org:33333'}]}
WIN=copy.deepcopy(BASE); WIN['cpu']['rx/0']=[0,1]; WIN['algo-perf']['rx/0']=180
REC={'status':'validated','workers':2,'profile':[0,1],'validated_hs':180,'applied_prefetch':None}
LIVE={'algo':'rx/0','hashrate':{'total':[180,180,None]},'connection':{'pool':'auto.c3pool.org:33333','uptime':20}}
class Lifecycle(unittest.TestCase):
    def test_store_wallet_and_signature(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); store=Store(root,'same'); store.save(WIN,{'rx/0':REC})
            other=copy.deepcopy(BASE); other['pools'][0]['user']='new-owner'
            actual,records=Store(root,'same').restore(other)
            self.assertEqual(actual['pools'][0]['user'],'new-owner'); self.assertEqual(actual['cpu']['rx/0'],[0,1]); self.assertEqual(records['rx/0']['status'],'validated')
            self.assertNotIn(OWNER,store.path.read_text()); self.assertEqual(Store(root,'changed').restore(other),(other,{}))
            store.clear(); self.assertIsNone(store.load())
    def test_autosave_cannot_overwrite_winner(self):
        runtime=copy.deepcopy(BASE); runtime['cpu']['rx/0']=[0,1,2,3]
        out=overlay_runtime(WIN,runtime,{'rx/0':REC}); self.assertEqual(out['cpu']['rx/0'],[0,1]); self.assertEqual(out['algo-perf']['rx/0'],180)
    def test_readiness_delayed(self):
        e=s.Engine(); e.alive=lambda:True
        with patch.object(s,'EXPECTED_POOL','auto.c3pool.org:33333'),patch.object(s,'summary',side_effect=[{}, {}, LIVE]),patch.object(s,'sleep') as wait:
            self.assertEqual(e.wait_ready('rx/0'),LIVE); self.assertEqual(wait.call_count,2)
    def test_fine_candidates(self):
        groups=[(i,i+96) for i in range(96)]
        self.assertEqual([len(x) for x in fine_cpus(groups,72)],[60,84]); self.assertEqual(len(set(fine_cpus(groups,72)[0])),60)
    def simulate(self, mode):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); log=root/'miner.log'; log.touch()
            for f,obj in [('config.json',BASE),('baseline.json',BASE),('wrapper.json',{'signature':'s','autotune':True,'pool-mode':'c3','fee':{'accept':mode=='fee','address':RECIPIENT if mode=='fee' else ''}})]:
                (root/f).write_text(json.dumps(obj))
            if mode in ('fee','rollback'): Store(root,'s').save(WIN,{'rx/0':REC})
            starts=[]; waits=[]; now=[0]; loop=[0]; fee=MagicMock(); fee.due.return_value=True
            class E:
                deadline=float('inf')
                def start(self,cfg,phase):
                    starts.append((phase,copy.deepcopy(cfg))); self.phase=phase; self.running=True
                    (root/'runtime.json').write_text(json.dumps(cfg))
                def stop(self): self.running=False
                def alive(self): return self.running
                def wait_ready(self,algo=None,timeout=300):
                    waits.append(self.phase)
                    if mode=='rollback' and len(waits)<=2: raise RuntimeError('simulated startup timeout')
                    return LIVE
            def sleep(seconds):
                now[0]+=max(seconds,65) if mode=='tune' else max(seconds,1)
                if (mode=='tune' and len(starts)>=2 and len(waits)>=2) or (mode=='fee' and len(starts)>=3 and len(waits)>=3) or (mode=='rollback' and len(waits)>=3): raise s.Stopping()
                loop[0]+=1
                if loop[0]>100: raise AssertionError('unexpected loop')
            def verify(engine,cfg,algo): return len(cfg['cpu'].get(algo,cfg['cpu']['rx']))
            with patch.object(s,'ROOT',root),patch.object(s,'LOG',log),patch.object(s,'Engine',E),patch.object(s,'summary',return_value=LIVE),patch.object(s,'sleep',side_effect=sleep),patch.object(s.time,'monotonic',side_effect=lambda:now[0]),patch.object(s,'diagnostics'),patch.object(s,'verify_workers',side_effect=verify),patch.object(s,'tune',return_value=(copy.deepcopy(WIN),copy.deepcopy(REC))),patch.object(s,'FeeClock',return_value=fee),patch.object(s.socket,'socket'),patch.object(s,'STOP',False):
                with self.assertRaises(s.Stopping): s.run()
            state=Store(root,'s').load(); return starts,waits,state,fee
    def test_tune_transition(self):
        starts,waits,state,_=self.simulate('tune'); self.assertEqual([x[0] for x in starts],['owner','owner']); self.assertEqual(starts[-1][1]['cpu']['rx/0'],[0,1]); self.assertEqual(state['records']['rx/0']['status'],'applied')
    def test_fee_transition(self):
        starts,waits,state,fee=self.simulate('fee'); self.assertEqual([x[0] for x in starts],['owner','developer-fee','owner']); self.assertEqual(starts[1][1]['pools'][0]['user'],RECIPIENT); self.assertEqual(starts[-1][1]['pools'][0]['user'],OWNER); self.assertEqual(starts[-1][1]['cpu']['rx/0'],[0,1]); fee.debit.assert_called_once(); self.assertEqual(state['records']['rx/0']['status'],'applied')
    def test_recovery_rollback(self):
        starts,waits,state,_=self.simulate('rollback'); self.assertEqual(starts[0][1]['cpu']['rx/0'],[0,1]); self.assertEqual(starts[1][1]['cpu']['rx/0'],[0,1]); self.assertNotIn('rx/0',starts[2][1]['cpu']); self.assertEqual(state['records']['rx/0']['status'],'rolled back')
if __name__=='__main__': unittest.main(verbosity=2)
