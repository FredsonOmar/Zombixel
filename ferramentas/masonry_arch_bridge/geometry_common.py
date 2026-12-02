"""Read-only transformed bridge geometry, in author coordinates X/Y/Z-up."""
from pathlib import Path
import importlib.util
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
DEFAULT=ROOT/'output/masonry-arch-bridge/staging/final-b.glb'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def collect(path):
    validator=load('arch_bridge_resource_parser',ROOT/'ferramentas/fuel_station/validate.py')
    matrices=load('arch_bridge_world_matrices',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    audit=validator.Audit(path);report=audit.run()
    if report['errors'] or report['warnings']:raise ValueError(report)
    nodes=[];seen=set()
    def visit(index,parent):
        if index in seen:raise ValueError('Cyclic or multiply parented node')
        seen.add(index);node=audit.doc['nodes'][index];matrix=parent@matrices.local_matrix(node)
        if not np.isfinite(matrix).all() or np.linalg.det(matrix[:3,:3])<=1e-12:raise ValueError('Invalid/reflected transform')
        if 'mesh' in node:
            parts=[]
            for primitive in audit.doc['meshes'][node['mesh']]['primitives']:
                if primitive.get('mode',4)!=4:raise ValueError('Not triangles')
                points=np.asarray(audit.accessor(primitive['attributes']['POSITION'])[1],float)
                points=points@matrix[:3,:3].T+matrix[:3,3]
                points=points[:,[0,2,1]]*[1,-1,1]
                indices=np.asarray(audit.accessor(primitive['indices'])[1],int).reshape(-1) if 'indices' in primitive else np.arange(len(points))
                parts.append(points[indices.reshape(-1,3)])
            nodes.append((node.get('name',str(index)),np.concatenate(parts)))
        for child in node.get('children',[]):visit(child,matrix)
    for index in audit.doc['scenes'][audit.doc.get('scene',0)]['nodes']:visit(index,np.eye(4))
    if not nodes:raise ValueError('No scene geometry')
    return nodes

def heights(faces,x,y):
    a=faces[:,0];u=faces[:,1]-a;v=faces[:,2]-a;det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    valid=np.abs(det)>1e-12;safe=np.where(valid,det,1.);dx=x-a[:,0];dy=y-a[:,1]
    s=(dx*v[:,1]-dy*v[:,0])/safe;t=(u[:,0]*dy-u[:,1]*dx)/safe
    return (a[:,2]+s*u[:,2]+t*v[:,2])[valid&(s>=-1e-8)&(t>=-1e-8)&(s+t<=1+1e-8)]
