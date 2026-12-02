"""Negative controls for the independent overlap-multiplicity observer."""
import copy,json
from pathlib import Path
import verify as v
v.InteriorChecks.setUpClass();case=v.InteriorChecks();original=v.InteriorChecks.added
key=max(original,key=v.area);results=[]
for mode in ('missing_face','duplicate_face'):
 changed=original.copy()
 if mode=='missing_face':
  changed[key]-=1
  if changed[key]==0:del changed[key]
 else:changed[key]+=1
 v.InteriorChecks.added=changed
 try:case.test_coverage_multiplicity_preserved_with_existing_overlapping_cheek_and_lower_wall_faces()
 except AssertionError:results.append({'mutation':mode,'rejected':True})
 else:raise RuntimeError('Coverage observer missed '+mode)
 finally:v.InteriorChecks.added=original
case.test_coverage_multiplicity_preserved_with_existing_overlapping_cheek_and_lower_wall_faces()
report={'passed':True,'negative_controls':results,'unmodified_GREEN':True,'no_model_file_written':True,'reason_for_prior_observer_changes':'Original entrance cheek/lower-wall side faces overlap and cannot be uniquely greedily attributed. Compare independent 2D oriented overlap-multiplicity instead. A 0.17 micrometre rounded bevel also falsely failed an extra angular filter despite meeting the unchanged 2 micrometre plane budget; preserve winding and validate imported NORMAL/TANGENT/UV channels separately.'}
out=v.BASE/'observer-controls.json'
if out.exists():raise FileExistsError(out)
out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
