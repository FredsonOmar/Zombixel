"""128: bounded additive geometric microrelief over the whole isolated127 sample.
Only POSITION.Z, NORMAL and TANGENT change. Artistic units, not measured plaster.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment128'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def microfield():
    rng=np.random.default_rng(128031)
    def layer(size):
        source=Image.fromarray(rng.integers(0,256,(size,size),dtype=np.uint8))
        return np.asarray(source.resize((401,401),Image.Resampling.BILINEAR),dtype=float)/255-.5
    return layer(320)*.0016+layer(140)*.0006


def frames(position,uv):
    # Weld only for adjacency; exported per-corner topology remains unchanged.
    unique,inverse=np.unique(position,axis=0,return_inverse=True)
    idx=inverse.reshape(-1,3);tri=position.reshape(-1,3,3).astype(float)
    raw=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);unit=raw/np.linalg.norm(raw,axis=1)[:,None]
    counts=np.zeros(len(unique),np.int32);adjacency=np.full((len(unique),8),-1,np.int32)
    for fi,vertices in enumerate(idx):
        for vi in vertices:
            adjacency[vi,counts[vi]]=fi;counts[vi]+=1
    assert counts.max()<=8
    normal=np.zeros_like(tri)
    for corner in range(3):
        for slot in range(8):
            adj=adjacency[idx[:,corner],slot];valid=adj>=0;safe=np.maximum(adj,0)
            accept=valid&(np.sum(unit*unit[safe],axis=1)>=np.cos(np.deg2rad(45)))
            normal[accept,corner]+=raw[safe[accept]]
    normal/=np.linalg.norm(normal,axis=2)[:,:,None]
    tex=uv.reshape(-1,3,2).astype(float);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0]
    d1=tex[:,1]-tex[:,0];d2=tex[:,2]-tex[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    tangent=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None]
    bitangent=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None]
    tangent=tangent[:,None,:]-normal*np.sum(tangent[:,None,:]*normal,axis=2)[:,:,None]
    tangent/=np.linalg.norm(tangent,axis=2)[:,:,None]
    w=np.where(np.sum(np.cross(normal,tangent)*bitangent[:,None,:],axis=2)>=0,1.,-1.)
    return normal.reshape(-1,3),np.concatenate((tangent,w[:,:,None]),axis=2).reshape(-1,4)


def main():
    target=Path(os.environ.get('PATCH128_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned128output required')
    claim=json.loads((OUT/'claim.json').read_text())
    assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for p,digest in claim['frozen_inputs'].items():assert sha(p)==digest,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))
    values=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values']
    encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode']
    doc,blob=helper['read'](claim['source_model']);original_length=len(blob)
    doc=copy.deepcopy(doc);p=doc['meshes'][0]['primitives'][0];position=values(doc,blob,p['attributes']['POSITION']).copy()
    ix=np.rint((position[:,0]-8.18)/.0015).astype(int);iy=np.rint((position[:,1]-4.38)/.0015).astype(int)
    change=microfield()[iy,ix];position[:,2]+=change
    normal,tangent=frames(position,values(doc,blob,p['attributes']['TEXCOORD_0']))
    for key,data,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:
        p['attributes'][key],blob=helper['append'](doc,blob,data,kind)
    # Preserve mesh/node/material names deliberately: this is the same form sample.
    target.mkdir();path=target/'candidate128.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,
            'source_model':claim['source_model'],'source_sha256':sha(claim['source_model']),
            'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),
            'old_bin_prefix_bytes':original_length,'changed_active_attributes':['POSITION.Z','NORMAL','TANGENT'],
            'additive_microfield':{'seed':128031,'resolution':[401,401],'bilinear_noise_sizes':[320,140],
                                   'amplitudes':[.0016,.0006],'max_absolute_budget':.0011},
            'delta_range_before_float32':[float(change.min()),float(change.max())],
            'material_unchanged':True,'grid_and_large_form_layout_unchanged':True,'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('PATCH128_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
