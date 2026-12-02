"""Wheel-specific convex face-overlap regression on transformed GLB geometry."""
from pathlib import Path
import argparse, ast, hashlib, importlib.util, json, types
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def library():
    path=ROOT/'ferramentas/bulk_material_storage_bays/test_joints.py'
    tree=ast.parse(path.read_text(encoding='utf8'))
    keep=[]
    for node in tree.body:
        if isinstance(node,ast.Import):
            if any(a.name=='test_geometry' for a in node.names):continue
        if isinstance(node,ast.FunctionDef) and node.name=='main':continue
        if isinstance(node,ast.If):continue
        keep.append(node)
    module=types.ModuleType('watermill_scoped_convex_observer');module.__file__=str(path)
    exec(compile(ast.Module(body=keep,type_ignores=[]),str(path),'exec'),module.__dict__)
    return module,path

def collect(path):
    file=ROOT/'ferramentas/forest_lookout_tower/validate.py'
    spec=importlib.util.spec_from_file_location('watermill_pair_resources',file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    audit=module.Audit(path.read_bytes());doc=audit.doc;result=[]
    def matrix(node):
        if 'matrix' in node:return np.asarray(node['matrix'],float).reshape(4,4).T
        x,y,z,w=node.get('rotation',[0,0,0,1]);q=np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])
        m=np.eye(4);m[:3,:3]=q@np.diag(node.get('scale',[1,1,1]));m[:3,3]=node.get('translation',[0,0,0]);return m
    def visit(i,parent):
        node=doc['nodes'][i];m=parent@matrix(node);name=node.get('name','')
        if 'mesh' in node and name.startswith('wheel_'):
            chunks=[]
            for prim in doc['meshes'][node['mesh']]['primitives']:
                _,v=audit.accessor(prim['attributes']['POSITION']);v=v@m[:3,:3].T+m[:3,3]
                _,idx=audit.accessor(prim['indices']);chunks.append(v[idx.astype(int).reshape(-1,3)])
            result.append((name,np.concatenate(chunks)))
        for child in node.get('children',[]):visit(child,m)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:visit(i,np.eye(4))
    return result

def check(path):
    sat,source=library();controls=sat.controls();nodes=collect(path)
    report=sat.inspect(nodes)
    duplicate=sat.inspect(nodes+[('negative_duplicate',nodes[0][1].copy())])
    report['raw_sat_passed']=report.pop('passed')
    # Named wheel joints may intersect for cosmetic attachment; all raw pairs
    # remain listed. Exterior same-facing coplanar overlaps are never allowed.
    receipt=json.loads((ROOT/'output/rural-watermill/wheel-report.json').read_text(encoding='utf8'))
    assert receipt['pass'] and receipt['input_sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
    allowed=set()
    for relation in receipt['checks']:
        if relation['check']=='blade_rim' and relation['pass']:
            allowed.add(tuple(sorted(relation['parts'])))
        if relation['check']=='spoke_rim' and relation['pass']:
            for rim in relation['contacting_rims']:
                allowed.add(tuple(sorted([relation['spoke'],rim])))
    unexpected=[pair for pair in report['positive_volume_pairs'] if tuple(sorted(pair)) not in allowed]
    report['allowed_contact_verified_mating_pairs']=[list(pair) for pair in sorted(allowed)]
    report['unexpected_volume_pairs']=unexpected
    report['passed']=not report['same_facing_coplanar_overlaps'] and not unexpected and bool(duplicate['same_facing_coplanar_overlaps'])
    report.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),synthetic_controls=controls,real_duplicate_rejected=bool(duplicate['same_facing_coplanar_overlaps']),observer_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),scope='Wheel rims/spokes/blades only; convexity asserted. Raw positive-volume mating pairs retained, not a zero-intersection or structural claim.')
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('model',type=Path);parser.add_argument('report',type=Path);args=parser.parse_args()
    report=check(args.model);args.report.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report,indent=2));raise SystemExit(0 if report['passed'] else 1)
