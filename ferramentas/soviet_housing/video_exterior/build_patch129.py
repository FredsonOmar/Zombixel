"""129 isolated compound angular aggregates; source127 small grains remain.
New lobes change macroprojection and ridge grouping, not light/color/micro-noise.
Heightfield study only: no overhangs, hidden construction or building edits.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment129'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
B=(8.18,8.78,4.38,4.98)


def clusters():
    rng=np.random.default_rng(129031);caprng=np.random.default_rng(129032)
    xs=np.linspace(B[0],B[1],401);ys=np.linspace(B[2],B[3],401)
    xx,yy=np.meshgrid(xs,ys);field=np.zeros_like(xx);records=[]
    for ci in range(42):
        cx=rng.uniform(B[0]+.025,B[1]-.025);cy=rng.uniform(B[2]+.025,B[3]-.025)
        scale=rng.uniform(.014,.032);height=rng.uniform(.008,.017);orientation=rng.uniform(0,2*np.pi)
        count=int(rng.integers(4,9));lobes=[]
        for li in range(count):
            angle=orientation+rng.uniform(-1.8,1.8);offset=rng.uniform(0,.72)*scale
            lx=cx+np.cos(angle)*offset;ly=cy+np.sin(angle)*offset
            rx=scale*rng.uniform(.35,.75);ry=scale*rng.uniform(.26,.64);amp=height*rng.uniform(.5,1)
            phi=orientation+rng.uniform(-1.6,1.6);sn,cs=np.sin(phi),np.cos(phi)
            ix=np.flatnonzero(abs(xs-lx)<max(rx,ry)*2);iy=np.flatnonzero(abs(ys-ly)<max(rx,ry)*2)
            x=xx[np.ix_(iy,ix)]-lx;y=yy[np.ix_(iy,ix)]-ly
            u=(x*cs+y*sn)/rx;v=(-x*sn+y*cs)/ry
            # Intersect inclined planes. No horizontal cap or common planar top.
            shape=np.full_like(u,100.);planes=[]
            facets=int(rng.integers(4,7))
            for a in np.linspace(0,2*np.pi,facets,endpoint=False)+rng.uniform(-.22,.22,facets):
                slope=rng.uniform(.62,1.45);intercept=rng.uniform(.65,1.1)
                shape=np.minimum(shape,intercept-slope*(np.cos(a)*u+np.sin(a)*v))
                planes.append([float(a),float(slope),float(intercept)])
            # Independent draws keep every original placement and side plane exact.
            # Two differently inclined caps blunt the spike into a short broken ridge.
            caps=[]
            for _ in range(2):
                intercept=caprng.uniform(.58,.86);sx,sy=caprng.uniform(-.32,.32,2)
                shape=np.minimum(shape,intercept+sx*u+sy*v)
                caps.append([float(intercept),float(sx),float(sy)])
            lobe=np.maximum(shape,0)*amp;where=np.ix_(iy,ix);field[where]=np.maximum(field[where],lobe)
            lobes.append({'center':[float(lx),float(ly)],'radii':[float(rx),float(ry)],'amplitude':float(amp),'orientation':float(phi),'planes':planes,'inclined_caps':caps})
        records.append({'id':ci,'center':[float(cx),float(cy)],'radius_proposal':float(scale),'height_proposal':float(height),'lobes':lobes})
    return field,records


def main():
    target=Path(os.environ.get('PATCH129_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned129output required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in claim['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))
    values=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values']
    frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames']
    encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode']
    doc,blob=helper['read'](claim['source_model']);original_length=len(blob);doc=copy.deepcopy(doc)
    p=doc['meshes'][0]['primitives'][0];position=values(doc,blob,p['attributes']['POSITION']).copy()
    ix=np.rint((position[:,0]-B[0])/.0015).astype(int);iy=np.rint((position[:,1]-B[2])/.0015).astype(int)
    field,records=clusters();oldz=position[:,2].copy();position[:,2]=np.maximum(oldz,4.5+field[iy,ix])
    normal,tangent=frames(position,values(doc,blob,p['attributes']['TEXCOORD_0']))
    for key,data,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:p['attributes'][key],blob=helper['append'](doc,blob,data,kind)
    target.mkdir();path=target/'candidate129.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,
            'source_model':claim['source_model'],'source_sha256':sha(claim['source_model']),
            'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'old_bin_prefix_bytes':original_length,
            'changed_active_attributes':['POSITION.Z','NORMAL','TANGENT'],'compound_cluster_records':records,
            'seed':129031,'cap_seed':129032,'bounds_artistic':list(B),'grid':[401,401],
            'union':'Maximum of source127 height and intersected inclined-plane lobes with two inclined peak caps; no additional microfield128.',
            'max_added_height_before_float32':float((position[:,2]-oldz).max()),
            'material_unchanged':True,'open_heightfield_no_overhangs':True,'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('PATCH129_BUILT',path,report['sha256'],flush=True)


if __name__=='__main__':main()
