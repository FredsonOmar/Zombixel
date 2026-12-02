"""Independent15 scope, exact corner preservation and native resource acceptance."""
from pathlib import Path
from collections import Counter
import argparse,copy,importlib.util,json,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
s=importlib.util.spec_from_file_location('wood15_independent',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py');assert s and s.loader
q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
EXPECTED={'secao_simetrica':348,'open_rail':0,'open_partial':0,'glazed_smooth':18,'glazed_siding':13,'glazed_aged':13}
def active(d):
    todo=list(d['scenes'][d.get('scene',0)]['nodes']);seen=set()
    while todo:
        i=todo.pop();assert i not in seen;seen.add(i);todo.extend(d['nodes'][i].get('children',[]))
    return seen
def corners(d,b,mesh,selected,old_role):
    result=Counter()
    for p in mesh['primitives']:
        role=d['materials'][p['material']]['name']
        if selected and role.startswith('coherent15_painted_wood'):role=old_role
        attrs={k:q.values(d,b,ai) for k,ai in p['attributes'].items() if not(selected and k in ['TEXCOORD_0','TANGENT'])};names=sorted(attrs);indices=q.values(d,b,p['indices']).reshape(-1).astype(int)
        for tri in indices.reshape(-1,3):
            rows=[b''.join(k.encode()+attrs[k][ix].tobytes() for k in names) for ix in tri]
            cyc=min(b''.join(rows[i:]+rows[:i]) for i in range(3));result[(role,hashlib.sha256(cyc).hexdigest())]+=1
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path,nargs='?');p.add_argument('--baseline',action='store_true');args=p.parse_args()
    claim=json.loads((UNIT/'claim.json').read_text())
    if args.baseline:
        for record in claim['sources'].values():
            d,b=q.read(record['path']);assert not any(m['name'].startswith('coherent15_') for m in d['materials'])
        print('EXPECTED_RED15: confirmed window and balcony frames still lack the selected13 wood finish');raise SystemExit(1)
    counts={};changed_triangles=0;decoded=0
    for name,expected in EXPECTED.items():
        record=claim['sources'][name];old,original=q.read(record['path']);path=args.directory/(name+'.glb');d,b,groups,tris,images=q.resource_check(path);decoded+=len(images)
        if expected==0:assert q.sha(path)==record['sha256'];counts[name]=0;continue
        assert b[:len(original)]==original
        for key in ['meshes','materials','accessors','bufferViews','images','textures']:
            assert d.get(key,[])[:len(old.get(key,[]))]==old.get(key,[]),key
        assert d['scenes']==old['scenes'] and d.get('animations')==old.get('animations') and len(d['nodes'])==len(old['nodes'])
        selected=0;preserved_sills=0
        for ni in active(old):
            node=old['nodes'][ni]
            if 'mesh' not in node:assert d['nodes'][ni]==node;continue
            oldmesh=old['meshes'][node['mesh']];roles={old['materials'][v['material']]['name'] for v in oldmesh['primitives']}
            chosen=(name=='secao_simetrica' and roles=={'primary_window_white_frames'} and 'sill' not in node['name']) or (name.startswith('glazed_') and roles=={'frame'})
            if not chosen:
                assert d['nodes'][ni]==node,node['name']
                if 'sill' in node['name'] and roles=={'primary_window_white_frames'}:preserved_sills+=1
                continue
            selected+=1;actual=d['nodes'][ni];normalized=copy.deepcopy(actual);normalized['mesh']=node['mesh'];assert normalized==node
            newmesh=d['meshes'][actual['mesh']];old_role=next(iter(roles));assert corners(d,b,newmesh,True,old_role)==corners(old,original,oldmesh,True,old_role),node['name']
            for p1 in newmesh['primitives']:
                mat=d['materials'][p1['material']];assert mat['name'] in ['coherent15_painted_wood','coherent15_painted_wood_small_bevel'];assert mat['pbrMetallicRoughness']['baseColorFactor']==[.38,.37,.35,1]
                assert ('normalTexture' in mat)==(mat['name']=='coherent15_painted_wood')
                uv=q.values(d,b,p1['attributes']['TEXCOORD_0']);assert uv.min()>=0 and uv.max()<=1
                changed_triangles+=q.values(d,b,p1['indices']).size//3
        assert selected==expected,(name,selected,expected)
        if name=='secao_simetrica':assert preserved_sills==26
        counts[name]=selected
        # Both active new materials must reference the exact13 atlas image bytes.
        atlas=json.loads((Path(claim['style_root'])/'textures/provenance.json').read_text())['sha256']
        for mat in [m for m in d['materials'] if m['name'].startswith('coherent15_')]:
            refs={'basecolor':mat['pbrMetallicRoughness']['baseColorTexture']['index'],'orm':mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']}
            if 'normalTexture' in mat:refs['normal']=mat['normalTexture']['index']
            for role,ti in refs.items():
                im=d['images'][d['textures'][ti]['source']];view=d['bufferViews'][im['bufferView']];raw=b[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']];assert hashlib.sha256(raw).hexdigest()==atlas[role]
    assert sum(counts.values())==392
    # Counter observer detects lost, duplicated and reassigned records.
    base=Counter({('wood','corner'):1});assert base!=Counter();assert base!=base+base;assert base!=Counter({('metal','corner'):1})
    for path,h in claim['protected'].items():assert q.sha(path)==h,path
    print('COHERENT15_RESOURCE_GREEN',json.dumps({'selected_frame_parts':counts,'total_parts':392,'selected_triangles':changed_triangles,'decoded_embedded_images_including_preserved_history':decoded,'all_selected_positions_normals_and_other_channels_exact':True,'unselected_nodes_materials_binary_prefix_exact':True,'sills_panels_metal_glass_doors_preserved':True,'style13_atlas_exact':True,'human_approval':False}))
if __name__=='__main__':main()
