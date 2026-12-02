"""Usermarked94Uframe: replace old recessed frame with3Lsection profiles.
No central filler or changes to leaves/handles/materials/acceptedtop.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-frame94'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def triangulate(poly):
    points=np.asarray(poly,dtype=float)
    # Signed shoelace, not the sum of local turns, determines polygon winding.
    signed=sum(points[i,0]*points[(i+1)%len(points),1]-points[(i+1)%len(points),0]*points[i,1] for i in range(len(points)))
    assert signed>0
    ids=list(range(len(points)));tri=[]
    cross=lambda a,b:float(a[0]*b[1]-a[1]*b[0])
    while len(ids)>3:
        for k,b in enumerate(ids):
            a,c=ids[k-1],ids[(k+1)%len(ids)];A,B,C=points[[a,b,c]]
            if cross(B-A,C-B)<=1e-12:continue
            if any(cross(B-A,points[j]-A)>=-1e-12 and cross(C-B,points[j]-B)>=-1e-12 and cross(A-C,points[j]-C)>=-1e-12 for j in ids if j not in (a,b,c)):continue
            tri.append((a,b,c));ids.pop(k);break
        else:raise RuntimeError('No valid ear in frame crosssection')
    tri.append(tuple(ids));return tri


def profile(poly,low,high,vertical=True):
    poly=np.asarray(poly,dtype=float);signed=sum(poly[i,0]*poly[(i+1)%len(poly),1]-poly[(i+1)%len(poly),0]*poly[i,1] for i in range(len(poly)))
    if signed<0:poly=poly[::-1]
    caps=triangulate(poly);n=len(poly)
    embed=lambda p,t:np.array((p[0],t,p[1])) if vertical else np.array((t,p[0],p[1]))
    lower=[embed(p,low) for p in poly];upper=[embed(p,high) for p in poly];direction=upper[0]-lower[0]
    normal=np.cross(lower[caps[0][1]]-lower[caps[0][0]],lower[caps[0][2]]-lower[caps[0][0]]);reverse=float(normal@direction)>0;tri=[]
    for cap in caps:
        order=cap[::-1] if reverse else cap;tri.append([lower[i] for i in order]);tri.append([upper[i] for i in order[::-1]])
    for i in range(n):
        j=(i+1)%n;quad=[lower[i],lower[j],upper[j],upper[i]] if reverse else [lower[i],upper[i],upper[j],lower[j]]
        tri.extend(([quad[0],quad[1],quad[2]],[quad[0],quad[2],quad[3]]))
    assert len(tri)==20
    return tri


def main():
    target=Path(os.environ.get('FRAME94_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned94 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','marked_reference','top_approval','previous_delivery'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    prev=json.loads(Path(c['previous_delivery']).read_text())
    for p,digest in prev['sources'].items():assert sha(p)==digest
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='frame94_buffers');outputs=[]
    x,X=c['outer_bounds_x'];inner,INNER=c['inner_bounds_x'];z,Z=c['return_back_z'],c['front_z'];back=c['front_back_z'];w=c['return_width'];bottom=c['base_y'];y,Y=c['header_inner_y'],c['header_outer_y']
    leftpoly=[(x,back),(inner-w,back),(inner-w,z),(inner,z),(inner,Z),(x,Z)]
    rightpoly=[(15-u,v) for u,v in leftpoly]
    toppoly=[(Y,back),(y+w,back),(y+w,z),(y,z),(y,Z),(Y,Z)]
    triangles=profile(leftpoly,bottom,y)+profile(rightpoly,bottom,y)+profile(toppoly,x,X,vertical=False)
    for row in c['before93_models']:
        assert sha(row['path'])==row['sha256'];old,original=helper['read'](row['path']);doc=copy.deepcopy(old);blob=original
        slots=[i for i,m in enumerate(old['meshes']) if m['name']=='primary_door_frame88'];assert len(slots)==1;mi=slots[0]
        assert sum(old['accessors'][p['indices']]['count']//3 for p in old['meshes'][mi]['primitives'])==84
        mat=next(i for i,m in enumerate(old['materials']) if m['name']=='primary_entrance_brown_leaf')
        blob=helper['add_mesh'](doc,blob,'primary_door_Uframe94',triangles,mat,reuse_mesh=mi)
        node=next(n for n in doc['nodes'] if n.get('mesh')==mi);node['extras']={'scope':c['scope'],'source_node':copy.deepcopy(next(n for n in old['nodes'] if n.get('mesh')==mi))}
        doc['nodes'][0]['extras']['door_frame94']={'scope':c['scope'],'marked_reference_sha256':c['marked_reference_sha256'],'profiles':3,'triangles':60,'opening_xy':[inner,INNER,bottom,y],'supersedes':'frame88recessedprofiles; no92fillers restored.'}
        doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob;outputs.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in outputs:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('FRAME94_MODEL',p,sha(p),flush=True)
    for row in c['before93_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
