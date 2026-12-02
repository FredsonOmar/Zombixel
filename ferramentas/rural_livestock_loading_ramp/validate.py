"""Offline audit of exported GLB. Coordinates below are glTF Y-up, depth = -Z.

Seat/step grid follows the supplied design, with 2 cm positional tolerance.
Finite surface samples are not a proof of structural integrity or collision.
This script only prints JSON; it never writes a report or modifies the asset.
"""
import base64
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'output/rural-livestock-loading-ramp/candidate.glb'
MANIFEST = DEFAULT.parent / 'sources.json'
_spec = importlib.util.spec_from_file_location('fountain_geometry', ROOT / 'ferramentas/plaza_dry_fountain/validate.py')
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
TOL = 0.02


def require(condition, message):
    if not condition:
        raise ValueError(message)


def hit_height(triangles, x, depth, start):
    hits = base.vertical_hits(triangles, x, -depth, start)
    return float(hits[0]) if len(hits) else None


def check_surface(triangles, x_range, depth_range, height, label):
    """Interior 3x3 rays: actual triangle surface, not bounding-box volume."""
    for fx in (0.15, 0.5, 0.85):
        for fd in (0.15, 0.5, 0.85):
            x = x_range[0] + fx * (x_range[1] - x_range[0])
            d = depth_range[0] + fd * (depth_range[1] - depth_range[0])
            h = hit_height(triangles, x, d, height + TOL)
            require(h is not None and abs(h-height) <= TOL,
                    f'{label}: missing surface at ({x:.3f}, {d:.3f}), got {h}, expected {height:.3f}')


def audit_grid(groups):
    for r in range(5):
        for side, xr in (('Left', (-5., -.7)), ('Right', (.7, 5.))):
            name = f'Seat row {r+1} {side}'
            support = f'Support row {r+1} {side}'
            require(name in groups and support in groups, f'Missing {name} or {support}')
            tri = groups[name]
            points = tri.reshape(-1, 3)
            # Match extents in all horizontal dimensions and top height.
            expected = [xr[0], xr[1], r*.8, (r+1)*.8, .5+r*.4]
            actual = [points[:,0].min(), points[:,0].max(), -points[:,2].max(), -points[:,2].min(), points[:,1].max()]
            require(np.allclose(actual, expected, atol=TOL, rtol=0), f'{name}: extents {actual}, expected {expected}')
            check_surface(tri, xr, (r*.8, (r+1)*.8), expected[-1], name)
            st = groups[support]; sp = st.reshape(-1,3)
            require(abs(sp[:,1].min()) <= TOL, f'{support}: not ground level')
            # Sample interior points within support footprint, and compare top face
            # to the actual seat underside, found by upward rays (reflected Y).
            xs = (sp[:,0].min(), sp[:,0].max()); ds = (-sp[:,2].max(), -sp[:,2].min())
            require(xs[1]-xs[0] > .04 and ds[1]-ds[0] > .04, f'{support}: footprint too small')
            require(xs[0] >= xr[0]-TOL and xs[1] <= xr[1]+TOL and ds[0] >= r*.8-TOL and ds[1] <= (r+1)*.8+TOL, f'{support}: outside seat footprint')
            reflected = tri.copy(); reflected[:,:,1] *= -1
            for fx in (.2, .5, .8):
                for fd in (.2, .5, .8):
                    x=xs[0]+fx*(xs[1]-xs[0]); d=ds[0]+fd*(ds[1]-ds[0])
                    top=hit_height(st,x,d,expected[-1]+TOL)
                    underside=hit_height(reflected,x,d,1.0)
                    require(top is not None and underside is not None and abs(top+underside)<=TOL, f'{support}: support/seat contact missing at ({x:.3f},{d:.3f}): {top}, {underside}')
    all_triangles=np.concatenate(list(groups.values()))
    for s in range(10):
        height=.3+s*.2
        for x in (-.5,0,.5):
            for d in (s*.4+.1,s*.4+.3):
                h=hit_height(all_triangles,x,d,height+2.0)
                require(h is not None and abs(h-height)<=TOL, f'Blocked aisle {s+1}: {h} expected {height}')
        name=f'Aisle step {s+1}'
        require(name in groups, f'Missing {name}')
        tri=groups[name]; p=tri.reshape(-1,3)
        actual=[p[:,0].min(),p[:,0].max(),-p[:,2].max(),-p[:,2].min(),p[:,1].max()]
        expected=[-.7,.7,s*.4,(s+1)*.4,.3+s*.2]
        require(np.allclose(actual,expected,atol=TOL,rtol=0), f'{name}: extents {actual}, expected {expected}')
        check_surface(tri,(-.7,.7),(s*.4,(s+1)*.4),expected[-1],name)


def image_payload(doc, blob, image, path):
    if 'bufferView' in image:
        v=doc['bufferViews'][image['bufferView']]; start=v.get('byteOffset',0); end=start+v['byteLength']
        require(v.get('buffer',0)==0 and 0<=start<end<=len(blob), 'invalid image bufferView')
        return blob[start:end]
    uri=image.get('uri','')
    if uri.startswith('data:'):
        return base64.b64decode(uri.split(',',1)[1],validate=True)
    target=(path.parent/uri).resolve()
    require(bool(uri) and target.is_relative_to(path.parent.resolve()), 'unsafe external image URI')
    return target.read_bytes()


def check_provenance(manifest):
    data=json.loads(Path(manifest).read_text(encoding='utf8'))
    entries=data if isinstance(data,list) else data.get('sources',[])
    require(isinstance(entries,list) and len(entries)>0, 'empty or invalid provenance sources')
    result=[]
    for e in entries:
        require(isinstance(e,dict) and 'path' in e and 'sha256' in e, 'source missing path or sha256')
        target=(ROOT/e['path']).resolve()
        require(target.is_relative_to(ROOT.resolve()), 'source path escapes project')
        digest=hashlib.sha256(target.read_bytes()).hexdigest()
        require(digest == e['sha256'], f'provenance hash mismatch: {e["path"]}')
        result.append({'path':e['path'],'sha256':digest})
    return result


def check(path=DEFAULT, manifest=MANIFEST):
    path=Path(path); doc,blob,raw=base.load_glb(path)
    groups={}; tangent_corners=0; triangle_count=0
    for ni,node,m in base.instances(doc):
        name=node.get('name',f'node {ni}')
        require(np.isfinite(m).all() and abs(np.linalg.det(m[:3,:3]))>1e-12, f'{name}: invalid transform')
        for prim in doc['meshes'][node['mesh']]['primitives']:
            require(prim.get('mode',4)==4, f'{name}: not triangles')
            a=prim['attributes']; require(all(k in a for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')), f'{name}: missing vertex attributes')
            p,n,t,uv=[base.accessor(doc,blob,a[k]).astype(float) for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')]
            require(len(p)>0 and n.shape==(len(p),3) and t.shape==(len(p),4) and uv.shape==(len(p),2), f'{name}: invalid attribute counts')
            require(all(np.isfinite(v).all() for v in (p,n,t,uv)), f'{name}: nonfinite attributes')
            ind=base.accessor(doc,blob,prim['indices']).ravel().astype(int) if 'indices' in prim else np.arange(len(p))
            require(len(ind)>0 and len(ind)%3==0 and ind.min()>=0 and ind.max()<len(p), f'{name}: invalid indices')
            ix=ind.reshape(-1,3); world=(np.c_[p,np.ones(len(p))]@m.T)[:,:3]; tri=world[ix]
            require((np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10).all(), f'{name}: degenerate triangle')
            stats=base.tangent_stats(p,n,t,uv,ix)
            require(stats['checked_corners']==stats['corners'] and not any(stats[k] for k in ('uv_degenerate_triangles','normal_nonunit','tangent_nonunit','nonorthogonal','invalid_w','opposed_tangent','wrong_handedness')), f'{name}: invalid tangent basis {stats}')
            groups.setdefault(name,[]).append(tri); triangle_count+=len(ix); tangent_corners+=stats['corners']
    require(bool(groups), 'empty scene')
    groups={k:np.concatenate(v) for k,v in groups.items()}
    import importlib.util
    spec=importlib.util.spec_from_file_location("ramp_geometry", ROOT / "ferramentas/rural_livestock_loading_ramp/geometry.py")
    geom=importlib.util.module_from_spec(spec);spec.loader.exec_module(geom)
    geometry=geom.validate(groups)
    require(geometry["ok"], "geometry: "+repr(geometry["errors"]))
    images=[]
    for im in doc.get('images',[]):
        payload=image_payload(doc,blob,im,path)
        with Image.open(io.BytesIO(payload)) as pic:
            pic.load(); images.append({'size':list(pic.size),'format':pic.format,'sha256':hashlib.sha256(payload).hexdigest()})
    sources=check_provenance(manifest)
    allpoints=np.concatenate(list(groups.values())).reshape(-1,3)
    return {'status':'pass','sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(groups),'geometry':geometry,'triangles':triangle_count,'tangent_corners':tangent_corners,'bounds_gltf':[allpoints.min(axis=0).tolist(),allpoints.max(axis=0).tolist()],'images':images,'sources':sources,'limitations':['Finite ray samples are not proof of complete support or collision.','Passage and contacts are sampled, not exhaustive.','No engine import, render, or aesthetic evaluation.']}


if __name__=='__main__':
    try:
        print(json.dumps(check(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT),indent=2))
    except Exception as exc:
        print(f'VALIDATION FAILED: {exc!r}',file=sys.stderr)
        raise SystemExit(1)
