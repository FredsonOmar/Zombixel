"""Publish only the same candidate already validated and rendered.
This is an explicit action; opening the viewer never builds or republishes.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'output/rural-barn'
DEST=ROOT/'assets/environment_3d/rural_barn'


def main():
    claim=json.loads((DEST/'production-claim.json').read_text(encoding='utf-8'))
    if claim['owner']!='neighborhood-shop-sequence':
        raise RuntimeError('Production namespace has another owner')
    subprocess.run([sys.executable,str(ROOT/'ferramentas/rural_barn/validate.py')],cwd=ROOT,check=True)
    subprocess.run([sys.executable,str(ROOT/'ferramentas/rural_barn/test_frame_contacts.py')],cwd=ROOT,check=True)
    candidate=STAGE/'candidate.glb'
    sha=hashlib.sha256(candidate.read_bytes()).hexdigest()
    validation=json.loads((STAGE/'validation.json').read_text(encoding='utf-8'))
    manifest=json.loads((STAGE/'render-manifest-final.json').read_text(encoding='utf-8'))
    if validation['sha256']!=sha or manifest['model_sha256']!=sha:
        raise RuntimeError('Candidate changed after validation or rendering')
    if {x['view'] for x in manifest['images']}!={'front_left','rear','detail'}:
        raise RuntimeError('Missing final inspection view')
    for record in manifest['images']:
        image=ROOT/record['file']
        if hashlib.sha256(image.read_bytes()).hexdigest()!=record['sha256']:
            raise RuntimeError('Inspection image changed: '+str(image))
        with Image.open(image) as decoded:
            decoded.load()
    spec=importlib.util.spec_from_file_location('barn_publication_audit',ROOT/'ferramentas/hospital_corridors/validate.py')
    reader=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    audit=reader.Audit(candidate)
    result=audit.run()
    points=[]
    def visit(index,parent):
        node=audit.doc['nodes'][index]
        if 'matrix' in node:
            local=np.array(node['matrix']).reshape(4,4).T
        else:
            x,y,z,w=node.get('rotation',[0,0,0,1])
            rot=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
            local=np.eye(4)
            local[:3,:3]=rot@np.diag(node.get('scale',[1,1,1]))
            local[:3,3]=node.get('translation',[0,0,0])
        world=parent@local
        if 'mesh' in node:
            for primitive in audit.doc['meshes'][node['mesh']]['primitives']:
                vertices=np.asarray(audit.accessor(primitive['attributes']['POSITION']))
                points.extend((world@np.c_[vertices,np.ones(len(vertices))].T).T[:,:3])
        for child in node.get('children',[]):
            visit(child,world)
    for index in audit.doc['scenes'][audit.doc.get('scene',0)]['nodes']:
        visit(index,np.eye(4))
    points=np.asarray(points)
    low,high=points.min(axis=0),points.max(axis=0)
    library=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
    sources=[x for x in library['assets'] if x['asset_id'] in ('wood_planks','concrete_floor_worn_001','roof_slates_02')]
    if len(sources)!=3:
        raise RuntimeError('Missing source provenance')
    for item in sources:
        for role,record in item['maps'].items():
            if hashlib.sha256((ROOT/record['path']).read_bytes()).hexdigest()!=record['sha256']:
                raise RuntimeError('PBR source changed: '+item['asset_id']+'/'+role)
    meta={'id':'rural_barn','label':'Celeiro rural — exterior','sha256':sha,'meshes':result['metrics']['meshes'],'triangles':result['metrics']['triangles'],'materials':len(audit.doc['materials']),'bounds_gltf_y_up':{'min':low.tolist(),'max':high.tolist(),'size':(high-low).tolist()},'method':'Original local script-authored Mixar/bpy geometry, not GUI or external generation','source':'ferramentas/rural_barn/build_checked.py','render_manifest':'output/rural-barn/render-manifest-final.json','provenance':sources,'status':'produced_awaiting_visual_approval','limitations':['Exterior static study only; closed doors, opaque cosmetic glazing and backed ventilation, not functional openings','No interior, collision, LOD, Godot visual acceptance or world integration','Contacts are AABB proximity; roof/gable closure is finite triangle-ray sampling, not structural certification']}
    final=DEST/'celeiro_rural.glb'
    if final.exists() and hashlib.sha256(final.read_bytes()).hexdigest()!=sha:
        raise RuntimeError('Refusing to replace an already published different revision')
    temporary=DEST/'celeiro_rural.glb.part'
    shutil.copy2(candidate,temporary)
    if hashlib.sha256(temporary.read_bytes()).hexdigest()!=sha:
        raise RuntimeError('Copied model bytes differ')
    temporary.replace(final)
    final.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:meta[k] for k in ('id','sha256','meshes','triangles','materials','bounds_gltf_y_up')},indent=2))


if __name__=='__main__':
    main()
