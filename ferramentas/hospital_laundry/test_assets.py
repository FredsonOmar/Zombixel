"""Offline audit of exported laundry GLB; no engine import or source writes."""
from pathlib import Path
import hashlib, io, json, math, sys, traceback
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'))
from validate import Audit
from tangent_check import audit_tangent_basis
MODEL=ROOT/'assets/environment_3d/hospital_laundry/hospital_laundry.glb'
OUT=ROOT/'output/hospital-laundry'

def transform(node):
    if 'matrix' in node:return np.array(node['matrix']).reshape(4,4).T
    x,y,z,w=node.get('rotation',[0,0,0,1]); s=node.get('scale',[1,1,1]); t=node.get('translation',[0,0,0])
    m=np.eye(4);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(s);m[:3,3]=t
    return m

def ray(tris, origin, direction):
    # Moller-Trumbore, double-sided, strictly forward intersections.
    if len(tris)==0:return []
    e1=tris[:,1]-tris[:,0];e2=tris[:,2]-tris[:,0];d=np.asarray(direction);h=np.cross(d,e2);a=np.einsum('ij,ij->i',e1,h);ok=np.abs(a)>1e-10; f=np.zeros_like(a);f[ok]=1/a[ok];s=np.asarray(origin)-tris[:,0];u=f*np.einsum('ij,ij->i',s,h);q=np.cross(s,e1);v=f*np.einsum('j,ij->i',d,q);dist=f*np.einsum('ij,ij->i',e2,q);mask=ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(dist>1e-7)
    return sorted(dist[mask].tolist())

def main():
    OUT.mkdir(parents=True,exist_ok=True);report={'checks':{},'failures':[],'limitations':['Finite ray samples are not physics certification; no collision, rendering, engine import or human visual approval.','Independent audit is not the full Khronos schema validator.','The cavity is a static shallow recess, not a functional drum or full machine interior.']}
    def check(name,condition,details):
        report['checks'][name]={'pass':bool(condition),'details':details}
        if not condition:report['failures'].append(name)
    try:
        a=Audit(MODEL);r=a.run();meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'));report['audit']=r
        check('container_accessors_indices_triangles',not r['errors'] and r['statistics']['meshes']==meta['meshes'] and r['statistics']['triangles']==meta['triangles'],r['errors'])
        sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
        check('model_hash',sha(MODEL)==meta['sha256'],{'actual':sha(MODEL),'expected':meta['sha256']})
        builds=[OUT/'determinism-a.glb',OUT/'determinism-b.glb']
        hashes=[sha(p) if p.exists() else None for p in builds]
        check('isolated_rebuild_determinism',all(h==sha(MODEL) for h in hashes),{'model':sha(MODEL),'isolated_rebuilds':hashes,'method':'Two factory-startup Mixar builds, build.py OUT overridden only in memory; no primary output write.'})
        source=[]
        for s in meta['sources']:
            p=ROOT/s['path']; source.append({'path':s['path'],'expected':s['sha256'],'actual':sha(p),'bytes':p.stat().st_size})
        check('source_hashes',len(source)==6 and all(x['expected']==x['actual'] for x in source),source)
        imgs=[]
        for i,im in enumerate(a.doc.get('images',[])):
            raw=a.view(im['bufferView'])[0] if 'bufferView' in im else a.read_uri(im['uri'])
            with Image.open(io.BytesIO(raw)) as image:
                image.load();imgs.append({'index':i,'size':list(image.size),'format':image.format,'mode':image.mode,'sha256':hashlib.sha256(raw).hexdigest()})
        check('image_decode',len(imgs)==6 and all(i['size']==[1024,1024] for i in imgs),imgs)
        tangent=audit_tangent_basis(a);check('uv_tangent_direction_handedness',tangent['passed'],tangent)
        bad=[];vertices=0
        for mesh in a.doc['meshes']:
            for p in mesh['primitives']:
                at=p['attributes']; n=np.array(a.accessor(at['NORMAL'])[1]);t=np.array(a.accessor(at['TANGENT'])[1]); uv=np.array(a.accessor(at['TEXCOORD_0'])[1]);vertices+=len(n)
                if np.max(np.abs(np.linalg.norm(n,axis=1)-1))>.002 or np.max(np.abs(np.linalg.norm(t[:,:3],axis=1)-1))>.002 or np.max(np.abs(np.sum(n*t[:,:3],axis=1)))>.002 or not np.all(np.isin(t[:,3],[-1,1])) or not np.isfinite(uv).all():bad.append(mesh.get('name'))
        check('normal_tangent_unit_orthogonal',not bad,{'vertices':vertices,'bad_meshes':bad,'tolerance':.002})
        nodes=a.doc['nodes'];parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
        def world(i):return world(parents[i])@transform(nodes[i]) if i in parents else transform(nodes[i])
        objects=[]
        for i,node in enumerate(nodes):
            if 'mesh' not in node:continue
            chunks=[]
            for p in a.doc['meshes'][node['mesh']]['primitives']:
                pts=np.array(a.accessor(p['attributes']['POSITION'])[1]);pts=(np.c_[pts,np.ones(len(pts))]@world(i).T)[:,:3];ids=np.array(a.accessor(p['indices'])[1]).reshape(-1) if 'indices' in p else np.arange(len(pts));chunks.append(pts[ids].reshape(-1,3,3))
            tri=np.concatenate(chunks);objects.append({'name':node.get('name',''), 'tri':tri,'min':tri.min(axis=(0,1)), 'max':tri.max(axis=(0,1))})
        def select(prefix):return [o for o in objects if o['name'].startswith(prefix)]
        def triangles(obs):return np.concatenate([o['tri'] for o in obs]) if obs else np.zeros((0,3,3))
        floor=triangles(select('Floor'))
        support=[]
        for prefix,count in [('Cart caster',4),('Machine foot',8),('Table leg',4)]:
            obs=select(prefix)
            for o in obs:
                center=(o['min']+o['max'])/2; x,y,z=center;hits=ray(floor,[x,.02,z],[0,-1,0]);bottom=o['min'][1];support.append({'name':o['name'],'bottom':float(bottom),'floor_distance':hits[0] if hits else None,'pass':bool(hits and abs(bottom-(.02-hits[0]))<.002)})
            if len(obs)!=count: support.append({'name':prefix,'expected_count':count,'actual_count':len(obs),'pass':False})
        check('feet_and_casters_floor_support',all(x['pass'] for x in support),support)
        cloth=select('Folded textile'); table=triangles(select('Sorting surface'));fabric=[]
        for o in cloth:
            center=(o['min']+o['max'])/2;bottom=o['min'][1];below=[q for q in cloth if q is not o and q['max'][1]<=bottom+.002];base=np.concatenate([table,triangles(below)])
            samples=[]
            for fx in (.25,.5,.75):
                for fz in (.25,.5,.75):
                    x=o['min'][0]+fx*(o['max'][0]-o['min'][0]);z=o['min'][2]+fz*(o['max'][2]-o['min'][2]);hit=ray(base,[x,bottom+.005,z],[0,-1,0]);samples.append(None if not hit else float(.005-hit[0]))
            fabric.append({'name':o['name'],'bottom':float(bottom),'gaps':samples,'pass':all(v is not None and abs(v)<.002 for v in samples)})
        check('linen_real_surface_support',len(cloth)==6 and all(f['pass'] for f in fabric),fabric)
        # Front normal in glTF is +Z, source -Y. Depth measured by ray hits.
        doors=[]
        for o in select('Recessed dark door glazing'):
            c=(o['min']+o['max'])/2
            panel=min(select('Perforated washer fascia'),key=lambda h:abs(((h['min']+h['max'])/2)[0]-c[0]))
            back=min(select('Dark cavity back'),key=lambda h:abs(((h['min']+h['max'])/2)[0]-c[0]))
            bezel=min(select('Steel door bezel'),key=lambda h:abs(((h['min']+h['max'])/2)[0]-c[0]))
            origin=[c[0],c[1],3]; glasshits=ray(o['tri'],origin,[0,0,-1]); panelcenter=ray(panel['tri'],origin,[0,0,-1]); backhits=ray(back['tri'],origin,[0,0,-1]);panelrim=ray(panel['tri'],[c[0]+.46,c[1],3],[0,0,-1])
            depth=(backhits[0]-glasshits[0]) if glasshits and backhits else 0
            doors.append({'name':o['name'],'panel_center_hits':len(panelcenter),'panel_rim_hits':len(panelrim),'glass_to_back_depth_m':depth,'pass':bool(not panelcenter and panelrim and depth>.25 and bezel['max'][2]>3-glasshits[0])})
        check('door_real_aperture_and_depth',len(doors)==2 and all(d['pass'] for d in doors),doors)
        check('cosmetic_controls',len(select('Unlabelled selector knob'))==2 and len(select('Unlabelled push button'))==6,{'knobs':len(select('Unlabelled selector knob')),'buttons':len(select('Unlabelled push button'))})
        gm=[m for m in a.doc['materials'] if m.get('name')=='Dark glass']
        check('glass_alpha',len(gm)==1 and gm[0].get('alphaMode')=='BLEND' and 0<gm[0]['pbrMetallicRoughness']['baseColorFactor'][3]<1,gm)
        cage=triangles([o for o in objects if o['name'].startswith('Basket')]); samples=[]
        # front/back rays through alternating spaces and wires, excluding edges
        for x in (1.1283,1.285,1.4417,1.5983,1.755,1.9117):
            for y in (.40,.60,.80):
                hits=ray(cage,[x,y,2],[0,0,-1]);samples.append({'x':x,'y':y,'hits':len(hits)})
        wire_hits=ray(cage,[1.05+.94/6,.6,2],[0,0,-1])
        check('cage_real_openings',len(cage)>0 and sum(s['hits']==0 for s in samples)>=9 and bool(wire_hits),{'samples':samples,'wire_control_hits':len(wire_hits),'triangle_count':len(cage),'note':'18 through-rays at six horizontal positions, 3 heights plus one positive wire control; not complete topology'})
    except Exception:
        report['failures'].append('audit_exception');report['exception']=traceback.format_exc()
    report['status']='failed' if report['failures'] else 'passed';(OUT/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print(json.dumps({'status':report['status'],'failures':report['failures'],'checks':list(report['checks'])},indent=2));return bool(report['failures'])
if __name__=='__main__':raise SystemExit(main())
