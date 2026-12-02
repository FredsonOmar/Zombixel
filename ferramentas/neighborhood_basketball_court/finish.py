"""Audit and guarded tangent repair of one frozen staging export; never publish."""
from pathlib import Path
import hashlib, importlib.util, json, re, shutil, sys
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/neighborhood-basketball-court'
def main():
 if len(sys.argv)!=2 or not re.fullmatch(r'run[1-9][0-9]*',sys.argv[1]): raise SystemExit('expected an explicit runN staging directory')
 folder=OUT/sys.argv[1]; raw=folder/'court.glb'; fixed=folder/'court-corrected.glb'
 spec=importlib.util.spec_from_file_location('correction',ROOT/'ferramentas/roadside_return_point/tangent_correction.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 report=m.module.RoadAudit(raw).run();(folder/'raw-audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 assert not report['errors']
 bases=[p['tangent_basis'] for p in report['primitives']]
 assert bases and all(x['status']=='checked' and x['vertex_triangle_samples'] and x['handedness_mismatch_samples']==x['vertex_triangle_samples'] and not x['uv_degenerate_triangles'] and not x['opposite_tangent_direction_samples'] and not x['normal_tangent_nonorthogonal_vertices_over_0_02'] for x in bases)
 shutil.copyfile(raw,fixed); result=m.correct(fixed,folder/'correction.json')
 again=m.correct(fixed,folder/'no-change.json'); assert again['status']=='already_correct'
 final=m.module.RoadAudit(fixed).run();(folder/'final-audit.json').write_text(json.dumps(final,indent=2),encoding='utf8')
 assert not final['errors'] and not final['warnings']
 print(json.dumps({'raw':hashlib.sha256(raw.read_bytes()).hexdigest(),'final':hashlib.sha256(fixed.read_bytes()).hexdigest(),'result':result,'idempotent':again}))
if __name__=='__main__':main()
