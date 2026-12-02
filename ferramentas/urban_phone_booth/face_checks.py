"""Booth face regression with declared FLOAT grid for proved axis-aligned boxes."""
from pathlib import Path
import argparse,hashlib,importlib.util,itertools,json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
base=load('booth_face_resource_helpers',ROOT/'ferramentas/freight_storage_container/face_checks.py')
def axis_box(faces):
 rounded=np.round(faces/1e-5)*1e-5
 v=np.unique(rounded.reshape(-1,3),axis=0);levels=[np.unique(v[:,k]) for k in range(3)]
 return len(v)==8 and all(len(x)==2 for x in levels) and {tuple(p) for p in v}==set(itertools.product(*levels))
def check(path):
 lib,source=base.library();lib.controls();nodes=base.collect(path);pairs=0;overlaps=[];boxes=[];volume=[]
 for n,f in nodes:
  if axis_box(f):boxes.append(n)
 for (n,a),(other,b) in itertools.combinations(nodes,2):
  if np.any(np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))<np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)))-lib.EPS):continue
  pairs+=1;aa=np.round(a/lib.EPS)*lib.EPS if n in boxes else a;bb=np.round(b/lib.EPS)*lib.EPS if other in boxes else b
  count,area=base.same_faces(aa,bb,lib)
  if count:overlaps.append({'nodes':[n,other],'triangle_pairs':count,'area_m2':area})
  if n in boxes and other in boxes and lib.positive_volume(aa,bb):volume.append([n,other])
 controls={'real_duplicate_rejected':base.same_faces(nodes[0][1],nodes[0][1],lib)[0]>0,'duplicate_positive_volume_rejected':lib.positive_volume(nodes[0][1],nodes[0][1])}
 # Named hardware laps are intentional and verified independently by triangle
 # contacts; retain raw volume pairs rather than claiming zero intersection.
 return {'passed':not overlaps and all(controls.values()),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'same_facing_coplanar_overlaps':overlaps,'raw_box_volume_pairs':volume,'box_components_proved':boxes,'candidate_pairs':pairs,'negative_controls':controls,'plane_grid_m':lib.EPS,'area_tolerance_m2':lib.AREA_EPS,'helper_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scope':'Proved eight-corner axis-aligned boxes compared on 1e-5m grid; cord remains raw triangles. Same-facing coplanar regression, not zero-volume or general self-intersection claim.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('report',type=Path);a=p.parse_args();r=check(a.model);a.report.write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r,indent=2));raise SystemExit(0 if r['passed'] else 1)
