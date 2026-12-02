"""Reconstruct invalid flat-surface T.xyz and derive W from exported UVs.
Only TANGENT bytes change; all other raw bytes must be preserved exactly.
No geometry, UVs, normals, materials or installed exporter code is modified.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, re, struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
STAGE=ROOT/'output/harvested-fiber-tuft/refinement-03b/staging'

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def repair(source,target):
    source=Path(source).resolve();target=Path(target).resolve()
    if source.parent!=STAGE.resolve() or target.parent!=STAGE.resolve() or target.suffix!='.glb':raise ValueError('Own staging GLBs only')
    builder=load('fiber02_guard',Path(__file__).with_name('build.py'))
    if builder.evidence_exists(target):raise FileExistsError('Target stem evidence exists')
    identity=builder.guard(); source_sha=sha(source)
    parser=load('fiber02_repair_parser',ROOT/'ferramentas/fuel_station/validate.py')
    basis=load('fiber02_repair_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    a=parser.Audit(source);r=a.run()
    other_errors=[e for e in r['errors'] if not re.fullmatch(r'mesh \d+ primitive \d+: \d+ invalid tangent vectors or handedness',e)]
    if other_errors or r['warnings']:raise ValueError(r)
    original=source.read_bytes();data=bytearray(original);base=28+struct.unpack_from('<I',data,12)[0]
    writes={};invalid_xyz=0;changed_w=0
    for mesh in a.doc['meshes']:
        for prim in mesh['primitives']:
            if prim.get('mode',4)!=4:raise ValueError('Triangle primitives required')
            attrs=prim['attributes'];p,uv,n,t=[np.asarray(a.accessor(attrs[k])[1],float) for k in ('POSITION','TEXCOORD_0','NORMAL','TANGENT')]
            ids=np.asarray(a.accessor(prim['indices'])[1],int).reshape(-1,3)
            acc=a.doc['accessors'][attrs['TANGENT']];view=a.doc['bufferViews'][acc['bufferView']]
            if acc['componentType']!=5126 or acc['type']!='VEC4' or view['buffer']!=0 or 'sparse' in acc:raise ValueError('Unsupported tangent storage')
            stride=view.get('byteStride',16)
            for tri in ids:
                e1,e2=p[tri[1:]]-p[tri[0]];d1,d2=uv[tri[1:]]-uv[tri[0]];det=d1[0]*d2[1]-d1[1]*d2[0]
                if abs(det)<1e-16:raise ValueError('Degenerate UV triangle')
                td=(e1*d2[1]-e2*d1[1])/det;bd=(e2*d1[0]-e1*d2[0])/det
                for j in tri:
                    normal=n[j]/np.linalg.norm(n[j]);expected=td-normal*np.dot(normal,td);expected/=np.linalg.norm(expected)
                    old=t[j,:3];length=np.linalg.norm(old)
                    good=abs(length-1)<1e-5 and abs(np.dot(normal,old))<1e-5 and np.dot(old,expected)>.999
                    xyz=old if good else expected
                    handed=float(np.dot(np.cross(normal,xyz),bd))
                    if not np.isfinite(handed) or abs(handed)<1e-20:raise ValueError('Unresolved handedness')
                    value=(*xyz,1. if handed>0 else -1.)
                    offset=base+view.get('byteOffset',0)+acc.get('byteOffset',0)+int(j)*stride
                    packed=struct.pack('<4f',*value)
                    if offset in writes and writes[offset]!=packed:raise ValueError('Shared vertex tangent disagreement')
                    if offset not in writes:
                        invalid_xyz+=int(not good);changed_w+=int(t[j,3]!=value[3])
                    writes[offset]=packed
    allowed=set()
    for offset,packed in writes.items():
        if not base<=offset<=len(data)-16:raise ValueError('Tangent outside BIN')
        data[offset:offset+16]=packed;allowed.update(range(offset,offset+16))
    changed=[i for i,(x,y) in enumerate(zip(original,data)) if x!=y]
    if any(i not in allowed for i in changed):raise ValueError('Non-tangent byte changed')
    builder.guard(identity)
    if sha(source)!=source_sha or builder.evidence_exists(target):raise RuntimeError('Inputs/target changed')
    with target.open('xb') as f:f.write(data)
    proof=basis.audit(target);precision=load('fiber02_precision_check',ROOT/'ferramentas/portable_fuel_container/build.py').inspect(target)['tangent_audit']
    passed=proof['passed'] and precision['bad_length_or_orthogonality_corners']==0 and precision['bad_tangent_direction_corners']==0
    report={'passed':bool(passed),'source_sha256':source_sha,'sha256':sha(target),'method':'Derive tangent frame from actual flat triangle POSITION/NORMAL/UV; preserve valid XYZ, reconstruct invalid XYZ, correct W by UV bitangent sign','reconstructed_xyz_vertices':invalid_xyz,'changed_w_vertices':changed_w,'changed_bytes':len(changed),'all_non_tangent_bytes_identical':True,'resource':proof,'precision':precision,'script_sha256':sha(Path(__file__))}
    with target.with_suffix('.repair.json').open('x',encoding='utf8') as f:json.dump(report,f,indent=2,allow_nan=False);f.write('\n')
    builder.guard(identity)
    if not passed:raise ValueError('Repaired output rejected; evidence preserved')
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('target',type=Path);args=ap.parse_args();r=repair(args.source,args.target);print(json.dumps({k:r[k] for k in ('passed','sha256','reconstructed_xyz_vertices','changed_w_vertices','all_non_tangent_bytes_identical')}))
