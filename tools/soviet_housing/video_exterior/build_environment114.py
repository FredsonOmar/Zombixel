"""114 user-marked right body cutback: only outer rim returns to facade."""
from pathlib import Path
import copy,hashlib,json,math,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment114'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def geometry(triangulate):
    angles=[i*math.pi/12 for i in range(7)];poly=[(4.005,4.17),(4.075,4.17),(4.052,4.632)]+[(4.046+.006*math.cos(a),4.654+.006*math.sin(a)) for a in angles]+[(4.015,4.66),(4.005,4.642),(4.005,4.632),(4.005,4.50)]
    if sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))<0:poly=poly[::-1]
    left=[(6.85+.018*(1-math.cos(a)),.018*(1-math.sin(a)),0,4.17) for a in angles]
    stations=left+[(8.058,0,0,4.17),(8.058,0,0,4.632),(8.125,0,0,4.632),(8.125,0,1,4.50)]+[(15-x,d,1,4.50) for x,d,_,_ in left[::-1]];rings=[]
    for x,trim,collar,cut in stations:
        ring=[]
        for y,z in poly:
            # Clip to actual sloped section, not a squash with a fictitious high lip.
            if z<cut:
                y=4.005 if y<4.04 else 4.075+(4.052-4.075)*(cut-4.17)/(4.632-4.17);z=cut
            z0=z-trim*np.clip((z-4.632)/.028,0,1);d=np.clip((z0-4.50)/.08,0,1)*collar;X=x+.012*d;Y=y+.0045*(y-4.0335)/.0185*d;Z=z0+.004*np.clip((z0-4.632)/.028,0,1)*collar;ring.append((X,Y,Z))
        rings.append(np.asarray(ring,float))
    triangles=[]
    for ring,reverse in ((rings[0],True),(rings[-1],False)):
        # Remove only identical consecutive clip points before cap tessellation.
        keep=[i for i in range(len(ring)) if not np.array_equal(ring[i],ring[i-1])];cap=ring[keep]
        for face in triangulate(cap[:,1:]):triangles.append(cap[list(face[::-1] if reverse else face)])
    for a,b in zip(rings,rings[1:]):
        for i in range(len(poly)):
            j=(i+1)%len(poly);q=[a[i],a[j],b[j],b[i]]
            for inds in ((0,1,2),(0,2,3)):
                t=np.asarray([q[k] for k in inds],np.float32).astype(float)
                if np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))>1e-10:triangles.append(t)
    # The coplanar cut face crosses the extra underside datum. Split its long
    # boundary once so it welds to both adjacent underside strips (no T-joint).
    result=[];point=np.array((8.058,4.005,4.50),np.float32).astype(float)
    for raw in triangles:
        face=np.asarray(raw,np.float32).astype(float)
        for i in range(3):
            a,b,c=face[i],face[(i+1)%3],face[(i+2)%3]
            if np.array_equal(a[:2],point[:2]) and np.array_equal(b[:2],point[:2]) and min(a[2],b[2])<point[2]<max(a[2],b[2]):
                result.extend(([a,point,c],[point,b,c]));break
        else:result.append(face)
    return np.asarray(result,np.float32).astype(float)


def main():
    target=Path(os.environ.get('ENVIRONMENT114_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment114 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';required={Path(__file__).resolve(),*[Path(__file__).with_name(n).resolve() for n in ('build_bulb81.py','build_frame94.py','build_inward95.py')]};deps={Path(p).resolve():v for p,v in c.get('recipe_dependencies',{}).items()};assert required.issubset(deps),'Missing recipe dependencies'
    for p in required:assert sha(p)==deps[p],'Recipe dependency changed: '+str(p)
    for k in ('source_delivery','accepted_window','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==v
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    h=load('build_bulb81.py');encode=load('build_inward95.py')['encode'];shape=geometry(load('build_frame94.py')['triangulate']);outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,blob=h['read'](row['path']);doc=copy.deepcopy(old);p=old['meshes'][136]['primitives'][0];assert old['meshes'][136]['name']=='first_window_sill100' and old['accessors'][p['indices']]['count']==1128 and old['materials'][p['material']]['name']=='primary_window_white_frames';blob=h['add_mesh'](doc,blob,'first_window_sill100',shape,p['material'],reuse_mesh=136);doc['nodes']=copy.deepcopy(old['nodes']);doc['nodes'][0]['extras']['environment114']={'scope':c['scope'],'mesh':136,'old_triangles':376,'new_triangles':len(shape),'net_triangles':len(shape)-376,'user_marked_reference_sha256':c['reference_sha256'],'environment113_contact_superseded':True,'visual_approval':'pending'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT114_MODEL',case,p,sha(p),'sill_triangles',len(shape),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
