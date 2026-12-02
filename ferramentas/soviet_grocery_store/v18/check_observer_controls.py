"""Negative controls mutate only in-memory observer counters, never GLB bytes."""
from pathlib import Path
import importlib.util,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];BASE=ROOT/'output/soviet-grocery-store/v18-corner'
s=importlib.util.spec_from_file_location('corner_observer_controls',HERE/'verify.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
if __name__=='__main__':
 out=BASE/'observer-controls.json'
 if out.exists():raise FileExistsError(out)
 v.JointChecks.setUpClass();cls=v.JointChecks;case=cls('test_no_missing_or_duplicate_clipped_surface_area');saved=cls.outputs.copy();key=max(saved,key=v.r.area);results=[]
 for label,delta in [('missing_corner_face',-1),('duplicate_corner_face',1)]:
  cls.outputs=saved.copy();cls.outputs[key]+=delta
  if cls.outputs[key]==0:del cls.outputs[key]
  try:case.test_no_missing_or_duplicate_clipped_surface_area()
  except AssertionError:results.append({'control':label,'rejected':True})
  else:raise AssertionError('Observer accepted '+label)
 cls.outputs=saved;case.test_no_missing_or_duplicate_clipped_surface_area();results.append({'control':'restored_candidate_coverage','passed':True})
 original=cls.new.copy();protected=max(cls.protected,key=v.r.area);cls.new[protected]-=1
 try:case.test_all_protected_corners_and_materials_exact()
 except AssertionError:results.append({'control':'missing_protected_face','rejected':True})
 else:raise AssertionError('Observer accepted changed protected face')
 cls.new=original;case.test_all_protected_corners_and_materials_exact();out.write_text(json.dumps({'passed':True,'model_unchanged':True,'controls':results},indent=2)+'\n');print(json.dumps(results))
