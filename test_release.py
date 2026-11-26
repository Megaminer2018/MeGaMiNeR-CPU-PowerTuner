import json, pathlib, tempfile, subprocess, sys, unittest, copy
from unittest.mock import patch
import supervise, persistence
HERE=pathlib.Path(__file__).resolve().parent
class Release(unittest.TestCase):
    def config(self,p,pool,extra):
        return subprocess.run([sys.executable,str(HERE/'configure.py'),str(p),'operator-wallet','rig1',pool,json.dumps(extra)],capture_output=True,text=True)
    def test_no_default_pool(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'config.json'; self.assertNotEqual(self.config(p,'',{'algorithm':'rx/0'}).returncode,0); self.assertFalse(p.exists())
    def test_direct_config_and_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'config.json'; e={'algorithm':'rx/0','autotune':True}; r=self.config(p,'stratum+tcp://example.invalid:3333',e); self.assertEqual(r.returncode,0,r.stderr); cfg=json.loads(p.read_text()); self.assertFalse(cfg['pools'][0]['tls']); self.assertFalse(json.loads(p.with_name('wrapper.json').read_text())['fee']['accept']); cfg['cpu']['rx/0']=[1,2]; sig=json.loads(p.with_name('wrapper.json').read_text())['signature']; persistence.Store(p.parent,sig).save(cfg,{}); r=self.config(p,'stratum+tcp://example.invalid:3333',e); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(json.loads(p.read_text())['cpu']['rx/0'],[1,2]); self.assertEqual(supervise.trial_config(cfg,'rx/0',[0],None)['pools'][0]['pass'],'rig1')
    def test_switch_and_fee_guard(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'config.json'; r=self.config(p,'example.invalid:443',{'pool-mode':'switch','autotune':True}); self.assertEqual(r.returncode,0,r.stderr); self.assertFalse(json.loads(p.with_name('wrapper.json').read_text())['autotune']); self.assertNotEqual(self.config(p,'example.invalid:443',{'pool-mode':'switch','developer-fee':{'accept':True}}).returncode,0)
    def test_connection_guard(self):
        with patch.object(supervise,'EXPECTED_POOL','example.invalid:3333'):
            s={'hashrate':{'total':[123]},'algo':'rx/0','connection':{'pool':'example.invalid:3333','uptime':5}}; self.assertTrue(supervise.active(s,'rx/0')); self.assertFalse(supervise.active(s,'ghostrider')); s['connection']['pool']='unexpected.invalid:3333'; self.assertFalse(supervise.active(s))
    def test_explicit_engine_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'config.json'; engine=p.with_name('fake'); engine.write_text('engine'); r=subprocess.run([sys.executable,str(HERE/'portable.py'),'--state-dir',d,'setup','--engine',str(engine),'--sha256','0'*64,'--pool','example.invalid:443','--wallet','x','--extra',str(HERE/'direct.example.json')],capture_output=True,text=True); self.assertNotEqual(r.returncode,0); self.assertFalse(p.exists())
if __name__=='__main__': unittest.main()
