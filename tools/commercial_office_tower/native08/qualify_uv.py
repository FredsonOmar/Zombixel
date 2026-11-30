"""Independent glTF/native UV correspondence under engine mesh quantization.
No producer imports. Budgets from source range/16-bit storage, not fitted residuals.
"""
from pathlib import Path
import json,struct,hashlib,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-08'
def qualify(attempt):
    raw=(OUT/'godot-inspection/model.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+n]);binary=raw[28+n:]
    def arr(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];size=np.dtype(dt).itemsize
        return np.ndarray((a['count'],w),dtype=dt,buffer=binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',w*size),size)).copy().astype(float)
    records=[]
    for mesh in doc['meshes']:
        p=mesh['primitives'][0];m=doc['materials'][p['material']]
        if m.get('extras',{}).get('origin_material') not in ['FacadePier','FacadeRidge','FacadeTrim']:continue
        native=json.loads((OUT/attempt/(mesh['name']+'-arrays.json')).read_text());at=p['attributes'];source=arr(at['POSITION']);u0=arr(at['TEXCOORD_0']);u1=arr(at['TEXCOORD_1']);pos=np.array(native['positions']);uv=np.array(native['uv']);uv2=np.array(native['uv2'])
        position_budget=max(float(np.ptp(source,axis=0).max())/65535*2,1e-6)
        uv0_budget=max(float(np.ptp(u0,axis=0).max())/65535*2,1e-6);uv1_budget=max(float(np.ptp(u1,axis=0).max())/65535*2,1e-6)
        worst_pos=worst_uv0=worst_uv1=0.;direct_fail=0;source_records=set()
        for i in range(len(pos)):
            ds=np.max(np.abs(source-pos[i]),axis=1);valid=np.where(ds<=position_budget)[0];assert len(valid),('native position outside storage budget',mesh['name'],i,float(ds.min()),position_budget)
            e0=np.max(np.abs(u0[valid]-uv2[i]),axis=1);e1=np.max(np.abs(u1[valid]-uv[i]),axis=1);fit=np.maximum(e0/uv0_budget,e1/uv1_budget);j=int(np.argmin(fit));assert fit[j]<=1,(mesh['name'],i,'swapped UV mapping not proven',fit[j])
            worst_pos=max(worst_pos,float(ds[valid[j]]));worst_uv0=max(worst_uv0,float(e0[j]));worst_uv1=max(worst_uv1,float(e1[j]));source_records.add(int(valid[j]))
            if np.min(np.maximum(np.max(np.abs(u0[valid]-uv[i]),axis=1)/uv0_budget,np.max(np.abs(u1[valid]-uv2[i]),axis=1)/uv1_budget))>1:direct_fail+=1
        assert direct_fail>0 and len(pos)==len(source)
        records.append({'mesh':mesh['name'],'vertices_checked':len(pos),'native_UV':'glTF TEXCOORD_1 (color)','native_UV2':'glTF TEXCOORD_0 (normal/roughness)','position_budget':position_budget,'UV0_budget':uv0_budget,'UV1_budget':uv1_budget,'max_position_delta':worst_pos,'max_UV0_delta':worst_uv0,'max_UV1_delta':worst_uv1,'wrong_direct_mapping_rejected_vertices':direct_fail,'quantization':'Bounded native import storage difference, not artwork displacement or widened scene preservation','passed':True})
    assert len(records)==9
    return {'passed':True,'model_sha256':hashlib.sha256(raw).hexdigest(),'mapping':'UV=color TEXCOORD_1; UV2=data TEXCOORD_0','meshes':records,'native_probe':'All-position string-key correspondence from initial probe failed due native compression; replaced by independent range-derived storage bounds on readback arrays, not by ignoring missing positions.'}
if __name__=='__main__':
    a=sys.argv[1];result=qualify(a);p=OUT/a/'uv-correspondence.json'
    with p.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps(result))
