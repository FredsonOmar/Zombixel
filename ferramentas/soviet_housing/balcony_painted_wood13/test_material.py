"""Independent material-only guard: no shape, glazing, hinge or other surface drift."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-painted-wood13'
s=importlib.util.spec_from_file_location('wood13_independent_resources',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)

def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',action='store_true');p.add_argument('--model',type=Path);args=p.parse_args();claim=json.loads((UNIT/'claim.json').read_text())
    d,b,groups,tris,images=q.resource_check(Path(claim['source_model']) if args.baseline else args.model)
    if args.baseline:
        assert not any(m['name']=='door13_painted_wood' for m in d['materials']);print('EXPECTED_RED_WOOD13: previous stamp material has no scan-based role atlas');raise SystemExit(1)
    old,original=q.read(claim['source_model']);assert b[:len(original)]==original
    for key in ['meshes','materials','images','textures','accessors','bufferViews']:assert d[key][:len(old[key])]==old[key],key
    assert d['scenes']==old['scenes'] and d['animations']==old['animations'] and len(d['nodes'])==len(old['nodes'])
    count=0
    for node,source in zip(d['nodes'],old['nodes']):
        if node==source:continue
        after=copy.deepcopy(node);after['mesh']=source['mesh'];assert after==source
        assert node['name'].startswith('balcony_door12_')
        newmesh=d['meshes'][node['mesh']];oldmesh=old['meshes'][source['mesh']];assert len(newmesh['primitives'])==len(oldmesh['primitives'])
        for actual,previous in zip(newmesh['primitives'],oldmesh['primitives']):
            normalized=copy.deepcopy(actual);normalized['material']=previous['material']
            for key in ['TEXCOORD_0','TANGENT']:normalized['attributes'][key]=previous['attributes'][key]
            assert normalized==previous,'geometry/normal/index or unrelated field changed'
            assert old['materials'][previous['material']]['name'] in ['door12_painted_wood','door12_painted_wood_small_bevel']
            role=d['materials'][actual['material']]['name'];assert role in ['door13_painted_wood','door13_painted_wood_small_bevel']
            uv=q.values(d,b,actual['attributes']['TEXCOORD_0']);assert uv.min()>=0 and uv.max()<=1
        count+=1
    assert count==96,count
    provenance=json.loads((UNIT/'textures/provenance.json').read_text());assert provenance['repeat_identical']
    for name,h in provenance['sha256'].items():
        im=next(v for v in d['images'] if v['name']=='wood13_'+name);v=d['bufferViews'][im['bufferView']];raw=b[v['byteOffset']:v['byteOffset']+v['byteLength']];assert hashlib.sha256(raw).hexdigest()==h
    for path,h in claim['protected'].items():assert q.sha(path)==h,path
    print('WOOD13_RESOURCE_GREEN',json.dumps({'changed_wood_nodes':count,'triangles':len(tris),'all_positions_normals_indices_exact':True,'glass_and_hierarchy_animation_exact':True,'other_materials_exact':True,'atlas_bound_to_verified_pngs':True,'source_prefix_exact':True,'human_approval':False,'sha256':q.sha(args.model)}))
if __name__=='__main__':main()
