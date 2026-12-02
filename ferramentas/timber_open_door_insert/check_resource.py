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
    module = load('open_door_resources', ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    result = module.audit(path)
    result['limitations'] = ['GLB resources, material slots and transformed flat normals only; geometry, render, engine and human approval are separate gates.']
    parser = load('open_door_material_parser', ROOT/'ferramentas/fuel_station/validate.py')
    audit = parser.Audit(path)
    report = audit.run()
    errors = list(report['errors']) + list(report['warnings'])
    rows = []
    controls = []
    source = json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
    material_source = next(row for row in source['assets'] if row['asset_id']=='wood_planks')
    assert material_source['license']=='CC0-1.0'
    mats = audit.doc.get('materials', [])
    if len(mats)!=3:
        errors.append('Expected timber leaf/panels plus analytical painted frame and grip and mounting metal')
    bindings = []
    if mats:
        mat = next(m for m in mats if m.get('name')=='Timber PBR')
        if mat.get('name')!='Timber PBR':errors.append('Expected one Timber PBR material')
        pbr = mat.get('pbrMetallicRoughness', {})
        slots = [('diffuse', pbr.get('baseColorTexture'), (0,1,2)), ('normal_opengl', mat.get('normalTexture'), (0,1,2)), ('roughness', pbr.get('metallicRoughnessTexture'), (1,))]
        for role, slot, channels in slots:
            if not slot:
                errors.append('Missing required PBR slot '+role)
                continue
            image = audit.doc['images'][audit.doc['textures'][slot['index']]['source']]
            data = audit.read_uri(image['uri']) if 'uri' in image else audit.view(image['bufferView'])[0]
            entry = material_source['maps'][role]
            source_path = ROOT/entry['path']
            if sha(source_path)!=entry['sha256']:
                errors.append('Source bytes changed '+role)
            with Image.open(io.BytesIO(data)) as exported, Image.open(source_path) as original:
                exported.load(); original.load()
                e = np.asarray(exported.convert('RGB'))
                o = np.asarray(original.convert('RGB'))
                if role=='roughness':
                    expected = np.asarray(original.convert('L'))
                    equal = e.shape[:2]==expected.shape and np.array_equal(e[:,:,1],expected)
                else:
                    equal = e.shape==o.shape and np.array_equal(e,o)
            if not equal:
                errors.append('Decoded PBR pixels differ from declared source '+role)
            bindings.append({'role':role,'source':entry['path'],'source_sha256':entry['sha256'],'decoded_pixels_match':bool(equal),'texcoord':slot.get('texCoord',0)})
        if pbr.get('metallicFactor',1)!=0 or mat.get('alphaMode','OPAQUE')!='OPAQUE':
            errors.append('Unexpected metallic/alpha timber material')
    analytical={'Dark painted frame analytical':([.055,.063,.06,1],.08,.65),'Dark metal grip analytical':([.045,.05,.055,1],.8,.4)}
    by_name={m.get('name'):m for m in mats}
    if set(by_name)!=set(analytical)|{'Timber PBR'}:errors.append('Unexpected material identities')
    for name,(color,metallic,roughness) in analytical.items():
        p=by_name.get(name,{}).get('pbrMetallicRoughness',{})
        if len(p.get('baseColorFactor',[]))!=4 or not np.allclose(p.get('baseColorFactor',[]),color,atol=1e-6) or abs(p.get('metallicFactor',1)-metallic)>1e-6 or abs(p.get('roughnessFactor',1)-roughness)>1e-6 or any('Texture' in k for k in p):
            errors.append('Wrong analytical material factors '+name)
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
                role='Dark painted frame analytical' if name.startswith('jamb_') or name=='header' else 'Dark metal grip analytical' if name.startswith(('mount_','pad_','standoff_')) or name=='grip_bar' else 'Timber PBR'
                expected=next(i for i,m in enumerate(mats) if m.get('name')==role)
                if primitive.get('material')!=expected:
                    errors.append('Primitive has wrong semantic material '+name)
                attrs = primitive['attributes']
                if role=='Timber PBR':
                    uv=np.asarray(audit.accessor(attrs['TEXCOORD_0'])[1],float)
                    if np.any(uv[:,0]<.12-1e-6) or np.any(uv[:,0]>.88+1e-6) or np.any(uv[:,1]<.28-1e-6) or np.any(uv[:,1]>.32+1e-6):
                        errors.append('Timber UV crop escaped '+name)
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
    if len(rows)!=13 or not all(controls):
        errors.append('Expected thirteen primitives with inverted-normal controls rejected')
    result['material_bindings'] = bindings
    result['normal_winding'] = {'primitives':rows,'corners':sum(row['corners'] for row in rows),'inverted_controls_rejected':controls}
    result['additional_errors'].extend(errors)
    result['passed'] = result['passed'] and not errors
    return result

if __name__=='__main__':
    proof = inspect(Path(sys.argv[1]).resolve())
    print(json.dumps(proof,allow_nan=False))
    sys.exit(0 if proof['passed'] else 1)
