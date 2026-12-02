"""Read-only transformed triangle access and single-JSON CLI utilities."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BAYS = ROOT / 'ferramentas' / 'bulk_material_storage_bays'

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def collect(path):
    # Exact-file imports avoid importing another asset's same-named audit/test.
    parser=load('jersey_barrier_resource_parser',ROOT/'ferramentas/fuel_station/validate.py')
    matrices=load('jersey_barrier_transform_reader',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    audit=parser.Audit(path);report=audit.run()
    if report['errors'] or report['warnings']:raise ValueError(report)
    nodes=[];seen=set()
    def visit(index,parent):
        if index in seen:raise ValueError('Cyclic or multiply-parented node')
        seen.add(index);node=audit.doc['nodes'][index];matrix=parent@matrices.local_matrix(node)
        if not np.isfinite(matrix).all() or np.linalg.det(matrix[:3,:3])<=1e-12:raise ValueError('Invalid/reflected transform')
        if 'mesh' in node:
            parts=[]
            for primitive in audit.doc['meshes'][node['mesh']]['primitives']:
                if primitive.get('mode',4)!=4:raise ValueError('Not triangles')
                points=np.asarray(audit.accessor(primitive['attributes']['POSITION'])[1],float)
                points=points@matrix[:3,:3].T+matrix[:3,3]
                points=points[:,[0,2,1]]*[1,-1,1]
                ids=np.asarray(audit.accessor(primitive['indices'])[1],int).reshape(-1) if 'indices' in primitive else np.arange(len(points))
                parts.append(points[ids.reshape(-1,3)])
            nodes.append((node.get('name',str(index)).lower(),np.concatenate(parts)))
        for child in node.get('children',[]):visit(child,matrix)
    for index in audit.doc['scenes'][audit.doc.get('scene',0)]['nodes']:visit(index,np.eye(4))
    if not nodes:raise ValueError('No scene geometry')
    return nodes

def heights(faces, x, y):
    a=faces[:,0,:]; e1=faces[:,1,:]-a; e2=faces[:,2,:]-a
    det=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]
    ok=np.abs(det)>1e-12; safe=np.where(ok,det,1.)
    dx=x-a[:,0]; dy=y-a[:,1]
    u=(dx*e2[:,1]-dy*e2[:,0])/safe
    v=(e1[:,0]*dy-e1[:,1]*dx)/safe
    return (a[:,2]+u*e1[:,2]+v*e2[:,2])[ok & (u>=-1e-8) & (v>=-1e-8) & (u+v<=1+1e-8)]

def cli(run):
    path = Path(sys.argv[1]) if len(sys.argv)==2 else None
    result={'passed':False,'sha256':None,'errors':[]}
    try:
        if path is None: raise ValueError('usage: script.py path.glb')
        result['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        result.update(run(collect(path)))
    except Exception as exc:
        result['passed']=False; result['errors'].append(type(exc).__name__+': '+str(exc))
    print(json.dumps(result, allow_nan=False))
    return 0 if result['passed'] else 1
