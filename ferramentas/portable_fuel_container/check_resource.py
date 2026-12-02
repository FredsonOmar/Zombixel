"""Explicit-path GLB resource, transformed NORMAL and actual PBR-slot inspection."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import sys
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inspect(path):
    module = load('container_resources', ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    result = module.audit(path)
    result['limitations'] = ['GLB resources, material slots and transformed flat normals only; geometry, render, engine and human approval are separate gates.']
    parser = load('container_material_parser', ROOT/'ferramentas/fuel_station/validate.py')
    audit = parser.Audit(path)
    report = audit.run()
    errors = list(report['errors']) + list(report['warnings'])
    rows = []
    controls = []
    mats=audit.doc.get('materials',[])
    analytical={'Subdued teal analytical':([.13,.22,.22,1],0,.62),'Dark closure analytical':([.08,.08,.075,1],.25,.50)}
    if audit.doc.get('images') or audit.doc.get('textures'):errors.append('Analytical prop must have no images or textures')
    by_name={m.get('name'):m for m in mats}
    if len(mats)!=2 or set(by_name)!=set(analytical):errors.append('Expected exact two analytical material identities')
    analytical_rows=[]
    for name,(color,metallic,roughness) in analytical.items():
        mat=by_name.get(name,{});p=mat.get('pbrMetallicRoughness',{})
        good=len(p.get('baseColorFactor',[]))==4 and np.allclose(p.get('baseColorFactor',[]),color,atol=1e-6) and abs(p.get('metallicFactor',1)-metallic)<1e-6 and abs(p.get('roughnessFactor',1)-roughness)<1e-6
        good=good and not any('Texture' in k for k in p) and not any('Texture' in k for k in mat) and mat.get('alphaMode','OPAQUE')=='OPAQUE'
        analytical_rows.append({'material':name,'passed':bool(good),'factors':p})
        if not good:errors.append('Wrong analytical material factors '+name)
    seen = set()
    def visit(index, parent):
        if index in seen:
            raise ValueError('Repeated scene node')
        seen.add(index)
        node = audit.doc['nodes'][index]
        matrix = parent @ module.local_matrix(node)
        if np.linalg.det(matrix[:3,:3])<=0:
            raise ValueError('Reflected/singular transform outside recipe')
        if 'mesh' in node:
            for primitive in audit.doc['meshes'][node['mesh']]['primitives']:
                name=node.get('name','').lower()
                role='Dark closure analytical' if name in ('neck','lid') else 'Subdued teal analytical'
                expected=next(i for i,m in enumerate(mats) if m.get('name')==role)
                if primitive.get('material')!=expected:
                    errors.append('Primitive has wrong semantic material '+name)
                attrs = primitive['attributes']
                points = np.asarray(audit.accessor(attrs['POSITION'])[1],float) @ matrix[:3,:3].T + matrix[:3,3]
                normals = np.asarray(audit.accessor(attrs['NORMAL'])[1],float) @ np.linalg.inv(matrix[:3,:3])
                normals /= np.linalg.norm(normals,axis=1)[:,None]
                ids = np.asarray(audit.accessor(primitive['indices'])[1],int).reshape(-1,3)
                tris = points[ids]
                face = np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
                face /= np.linalg.norm(face,axis=1)[:,None]
                alignment = np.einsum('ij,ikj->ik',face,normals[ids])
                passed = bool(np.all(alignment>.9999))
                rows.append({'node':node.get('name'),'corners':int(alignment.size),'min_alignment':float(alignment.min()),'passed':passed})
                controls.append(bool(not np.all(-alignment>.9999)))
                if not passed:
                    errors.append('Transformed NORMAL differs from flat winding '+node.get('name',''))
        for child in node.get('children',[]):
            visit(child,matrix)
    for index in audit.doc['scenes'][audit.doc.get('scene',0)]['nodes']:
        visit(index,np.eye(4))
    if len(rows)!=6 or not all(controls):
        errors.append('Expected six primitives with inverted-normal controls rejected')
    result['analytical_materials'] = analytical_rows
    result['normal_winding'] = {'primitives':rows,'corners':sum(row['corners'] for row in rows),'inverted_controls_rejected':controls}
    result['additional_errors'].extend(errors)
    result['passed'] = result['passed'] and not errors
    return result

if __name__=='__main__':
    proof = inspect(Path(sys.argv[1]).resolve())
    print(json.dumps(proof,allow_nan=False))
    sys.exit(0 if proof['passed'] else 1)
