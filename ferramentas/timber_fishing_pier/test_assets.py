"""Offline pier audit; no Godot. Run: python -B ferramentas/timber_fishing_pier/test_assets.py
PIER_MODEL overrides output/timber-fishing-pier/round-a/pier_madeira.glb.
Uses numpy and Pillow plus independent project validators. Coordinates in geometry
checks are author's Blender axes (x, depth y, height z); GLB is glTF Y-up.
Finite triangle rays are evidence, not a physics/structural or visual certification.
"""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/timber-fishing-pier'
MODEL = Path(os.environ.get('PIER_MODEL', OUT / 'round-a/pier_madeira.glb'))
TOL = .025

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

base = load('pier_independent_geometry', 'ferramentas/plaza_dry_fountain/validate.py')
ramp = load('pier_independent_sources', 'ferramentas/rural_livestock_loading_ramp/validate.py')
resource = load('pier_independent_glb', 'ferramentas/fuel_station/validate.py')

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def category(groups, text):
    found = [v for k, v in groups.items() if k.casefold().startswith(text.casefold())]
    require(found, 'Missing geometry: ' + text)
    return found

def hit(tri, x, depth, start):
    h = base.vertical_hits(tri, x, -depth, start)
    return float(h[0]) if len(h) else None

def underside(tri, x, depth):
    reflected = tri.copy()
    reflected[:, :, 1] *= -1
    h = hit(reflected, x, depth, 100.)
    return None if h is None else -h

def contact(upper, lower, x, y, label):
    bottom = underside(upper, x, y)
    top = hit(lower, x, y, 20.)
    require(bottom is not None and top is not None and -.035 <= bottom-top <= TOL,
            f'{label}: missing contact at {x:.3f},{y:.3f}: bottom={bottom}, top={top}')

def bounds(tri):
    p = tri.reshape(-1, 3)
    return (float(p[:, 0].min()), float(p[:, 0].max()),
            float(-p[:, 2].max()), float(-p[:, 2].min()),
            float(p[:, 1].min()), float(p[:, 1].max()))

def near(a, b):
    return abs(a-b) <= TOL

def geometry(groups):
    walkway = category(groups, 'Tábua passadiço')
    platform = category(groups, 'Tábua plataforma')
    wb = np.concatenate(category(groups, 'Longarina passadiço'))
    pb = np.concatenate(category(groups, 'Longarina plataforma'))
    wc = np.concatenate(category(groups, 'Travessa passadiço'))
    pc = np.concatenate(category(groups, 'Travessa plataforma'))
    ws = np.concatenate(category(groups, 'Estaca passadiço'))
    ps = np.concatenate(category(groups, 'Estaca plataforma'))
    count = 0
    for boards, beams, axis in ((walkway, wb, 'x'), (platform, pb, 'y')):
        for board in boards:
            x0,x1,y0,y1,z0,z1 = bounds(board)
            require(near(z0,1.14) and near(z1,1.22), f'board elevation: {bounds(board)}')
            positions = (-.7,.7) if axis == 'x' else (7.3,9.1)
            for v in positions:
                if axis == 'x' and x0+1e-4 < v < x1-1e-4:
                    contact(board, beams, v, (y0+y1)/2, 'board/beam'); count += 1
                elif axis == 'y' and y0+1e-4 < v < y1-1e-4:
                    contact(board, beams, (x0+x1)/2, v, 'board/beam'); count += 1
            require((x0 < -.7 and x1 > .7) if axis == 'x' else (y0 < 7.3 and y1 > 9.1), 'board does not span supports')
    for x in (-.7,.7):
        for y in (.5,2.,3.5,5.,6.5):
            contact(wb,wc,x,y,'walkway beam/crosspiece')
            contact(wc,ws,x,y,'walkway crosspiece/pile')
            top=hit(ws,x,y,2.); bottom=underside(ws,x,y)
            require(top is not None and bottom is not None and near(top,.76) and near(bottom,0), 'walkway pile height')
            count += 2
    for x in (-2.7,0.,2.7):
        for y in (7.3,9.1):
            contact(pb,pc,x,y,'platform beam/crosspiece')
            contact(pc,ps,x,y,'platform crosspiece/pile')
            top=hit(ps,x,y,2.); bottom=underside(ps,x,y)
            require(top is not None and bottom is not None and near(top,.76) and near(bottom,0), 'platform pile height')
            count += 2
    deck = np.concatenate(walkway+platform)
    alltri = np.concatenate(list(groups.values()))
    # Sample centre aisle: deck top and unobstructed air above; gaps are avoided
    # by using actual board centres. Negative-depth approach has no overhead hit.
    for board in walkway:
        x0,x1,y0,y1,_,_ = bounds(board)
        y=(y0+y1)/2
        if y < 0 or y > 7: continue
        h=hit(alltri,0,y,10.)
        require(h is not None and near(h,1.22), f'blocked walkway at y={y}: {h}')
    for x in (-.45,0.,.45):
        for y in (-.5,-.2):
            require(hit(alltri,x,y,10.) is None, f'blocked entrance at {x},{y}')
    require(min(bounds(b)[2] for b in platform) <= 7. + TOL and max(bounds(b)[3] for b in platform) >= 9.4-TOL, 'platform depth extent')
    require(count > 0, 'no contacts checked')
    return {'contact_samples':count,'walkway_boards':len(walkway),'platform_boards':len(platform), 'tolerance_m':TOL}

def extract(path):
    audit=resource.Audit(path)
    report=audit.run()
    require(not report['errors'], 'GLB resource errors: '+repr(report['errors']))
    require(not report['warnings'], 'GLB resource warnings: '+repr(report['warnings']))
    doc,blob,raw=base.load_glb(path)
    groups={}; triangles=0; corners=0
    for ni,node,m in base.instances(doc):
        name=node.get('name',str(ni))
        require(np.isfinite(m).all() and abs(np.linalg.det(m[:3,:3]))>1e-12, name+': transform')
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            require(primitive.get('mode',4)==4, name+': not triangles')
            attrs=primitive['attributes']
            require(all(k in attrs for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')), name+': missing attributes')
            p,n,t,uv=[base.accessor(doc,blob,attrs[k]).astype(float) for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')]
            require(len(p)>0 and n.shape==(len(p),3) and t.shape==(len(p),4) and uv.shape==(len(p),2) and all(np.isfinite(a).all() for a in (p,n,t,uv)),name+': attributes')
            ind=base.accessor(doc,blob,primitive['indices']).ravel().astype(int) if 'indices' in primitive else np.arange(len(p))
            require(len(ind)>0 and len(ind)%3==0 and ind.min()>=0 and ind.max()<len(p), name+': indices')
            ix=ind.reshape(-1,3); world=(np.c_[p,np.ones(len(p))]@m.T)[:,:3]; tri=world[ix]
            require((np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10).all(),name+': degenerate geometry')
            s=base.tangent_stats(p,n,t,uv,ix)
            require(s['checked_corners']==s['corners'] and not any(s[k] for k in ('uv_degenerate_triangles','normal_nonunit','tangent_nonunit','nonorthogonal','invalid_w','opposed_tangent','wrong_handedness')),name+': tangent '+repr(s))
            groups.setdefault(name,[]).append(tri); triangles+=len(ix); corners+=s['corners']
    require(groups, 'empty scene')
    return doc,blob,raw,{k:np.concatenate(v) for k,v in groups.items()},triangles,corners

def check(path):
    doc,blob,raw,groups,triangles,corners=extract(path)
    images=[]
    for im in doc.get('images',[]):
        payload=ramp.image_payload(doc,blob,im,path)
        with Image.open(io.BytesIO(payload)) as image:
            image.load(); images.append({'size':list(image.size),'format':image.format,'sha256':hashlib.sha256(payload).hexdigest()})
    require(images, 'no images')
    meta=json.loads(path.with_suffix('.asset.json').read_text(encoding='utf8'))
    require(meta.get('id')=='timber_fishing_pier' and meta.get('sha256')==hashlib.sha256(raw).hexdigest(), 'sidecar identity or GLB hash mismatch')
    sources=meta.get('sources'); require(isinstance(sources,list) and sources, 'missing provenance')
    for source in sources:
        target=(ROOT/source['path']).resolve()
        require(target.is_relative_to(ROOT.resolve()), 'source path outside project')
        require(hashlib.sha256(target.read_bytes()).hexdigest()==source['sha256'], 'source hash mismatch: '+source['path'])
    return {'status':'pass','model':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'triangles':triangles,'tangent_corners':corners,'images':images,'sources':sources,'geometry':geometry(groups),'limitations':['Finite rays do not prove full support, clearance, collision or structural safety.','No Godot import, rendering, gameplay or visual approval.']}

class PierTests(unittest.TestCase):
    def test_candidate(self):
        result=check(MODEL)
        (OUT/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        self.assertEqual(result['status'],'pass')
    def test_geometry_negative_on_candidate(self):
        _,_,_,groups,_,_=extract(MODEL)
        damaged={k:v for k,v in groups.items() if not k.casefold().startswith('estaca passadiço')}
        with self.assertRaises(ValueError):
            geometry(damaged)
        # Inject an actual triangle into the open approach, not merely an AABB.
        blocked=dict(groups)
        blocked['synthetic obstruction']=np.array([[[-1.,2.,.7],[1.,2.,.7],[0.,2.,0.]]])
        with self.assertRaises(ValueError):
            geometry(blocked)
    def test_tangent_negative(self):
        p=np.array([[0.,0,0],[1,0,0],[0,1,0]])
        n=np.tile([0.,0,1],(3,1)); uv=np.array([[0.,0],[1,0],[0,1]]); ix=np.array([[0,1,2]])
        t=np.tile([1.,0,0,1],(3,1))
        self.assertEqual(base.tangent_stats(p,n,t,uv,ix)['wrong_handedness'],0)
        t[:,3]=-1
        self.assertGreater(base.tangent_stats(p,n,t,uv,ix)['wrong_handedness'],0)
        self.assertGreater(base.tangent_stats(p,n,t,np.zeros((3,2)),ix)['uv_degenerate_triangles'],0)
    def test_missing_resource_and_provenance(self):
        with self.assertRaises((FileNotFoundError,ValueError)):
            extract(OUT/'nonexistent.glb')
        with self.assertRaises((FileNotFoundError,ValueError)):
            ramp.check_provenance(OUT/'nonexistent-sources.json')
    def test_contact_and_opening_negatives(self):
        # Two horizontal triangles in glTF coordinates, true surface intersections.
        def plane(y):
            return np.array([[[-1,y,-1],[1,y,-1],[1,y,1]],[[-1,y,-1],[1,y,1],[-1,y,1]]],float)
        contact(plane(1),plane(1),0,0,'positive')
        with self.assertRaises(ValueError): contact(plane(1),plane(.8),0,0,'floating')
        self.assertIsNone(hit(plane(2),2,0,10))
        self.assertIsNotNone(hit(plane(2),0,0,10))

if __name__=='__main__':
    unittest.main(verbosity=2)
