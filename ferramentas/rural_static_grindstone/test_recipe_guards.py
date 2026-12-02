"""Exercise real builder and pipeline before side effects; no fake build results."""
from pathlib import Path
from unittest.mock import patch
import importlib.util,json,sys,unittest
HERE=Path(__file__).resolve().parent

def load(name):
 s=importlib.util.spec_from_file_location('staticgrindstone_guards_'+name,HERE/(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=load('build');P=load('build_all')
class SideEffectReached(Exception):pass
class GuardTests(unittest.TestCase):
 def setUp(self):
  self.a,self.p=[json.loads((HERE/n).read_text(encoding='utf8')) for n in ['ownership.json','production.json']]
  self.read=Path.read_text
 def patched_read(self,a,p):
  def read(path,*args,**kw):return json.dumps(a) if path==HERE/'ownership.json' else json.dumps(p) if path==HERE/'production.json' else self.read(path,*args,**kw)
  return read
 def cases(self):
  return [('reserved',{**self.a,'status':'reserved'},self.p,True),('published',{**self.a,'status':'published_for_visual_review_not_engine_integrated'},self.p,True)]+[(key,{**self.a,key:value},self.p,False) for key,value in [('owner','foreign'),('asset_id','foreign'),('token','foreign'),('status','released')]]+[(key,self.a,{**self.p,key:'foreign'},False) for key in ['owner','asset_id','claim_token']]
 def test_direct_builder_identity(self):
  for name,a,p,valid in self.cases():
   with self.subTest(case=name),patch.object(Path,'read_text',self.patched_read(a,p)):
    if valid:self.assertTrue(B.claim())
    else:
     with self.assertRaisesRegex(RuntimeError,'ownership'):B.claim()
 def test_actual_builder_entry_before_first_write(self):
  for name,a,p,valid in self.cases():
   effects=[]
   def stop(*args,**kw):effects.append('mkdir');raise SideEffectReached()
   with self.subTest(case=name),patch.object(Path,'read_text',self.patched_read(a,p)),patch.object(Path,'exists',return_value=False),patch.object(Path,'mkdir',stop),patch.object(sys,'argv',['build.py','--',str(B.STAGING/'guard-fixture-no-write')]):
    with self.assertRaises(SideEffectReached if valid else RuntimeError):B.main()
   self.assertEqual(effects,['mkdir'] if valid else [])
 def test_actual_pipeline_identity_not_replacing_builder_claim(self):
  for name,a,p,valid in self.cases():
   effects=[]
   def stop(*args,**kw):effects.append('run');raise SideEffectReached()
   # snapshot is metadata-only; interception avoids depending on a worker's
   # partially authored QA file and is NOT an acceptance/build proof.
   with self.subTest(case=name),patch.object(Path,'read_text',self.patched_read(a,p)),patch.object(Path,'exists',return_value=False),patch.object(P,'snapshot',return_value={}),patch.object(P,'run',stop),patch.object(sys,'argv',['build_all.py','--output',str(P.STAGING/'guard-fixture-no-write')]):
    with self.assertRaises(SideEffectReached if valid else RuntimeError):P.main()
   self.assertEqual(effects,['run'] if valid else [])
 def test_builder_default_is_new_owned_staging(self):
  self.assertTrue(B.DEFAULT.is_relative_to(B.STAGING));self.assertNotEqual(B.DEFAULT,B.STAGING)
 def test_builder_and_pipeline_reject_existing_target(self):
  # Path.exists must return true only for destination; configuration reads
  # remain actual reads. No bpy import or process launch is reached.
  for m,args in [(B,['build.py','--',str(B.STAGING/'existing-fixture')]),(P,['build_all.py','--output',str(P.STAGING/'existing-fixture')])]:
   with self.subTest(module=m.__name__),patch.object(Path,'exists',return_value=True),patch.object(Path,'mkdir',side_effect=AssertionError('unexpected mkdir')),patch.object(sys,'argv',args):
    with self.assertRaises(FileExistsError):m.main()
 def test_builder_and_pipeline_reject_outside(self):
  for m,args in [(B,['build.py','--',str(B.ROOT/'assets/environment_3d/forbidden')]),(P,['build_all.py','--output',str(P.R/'assets/environment_3d/forbidden')])]:
   with self.subTest(module=m.__name__),patch.object(Path,'mkdir',side_effect=AssertionError('unexpected mkdir')),patch.object(sys,'argv',args):
    with self.assertRaises(ValueError):m.main()
if __name__=='__main__':unittest.main(verbosity=2)
