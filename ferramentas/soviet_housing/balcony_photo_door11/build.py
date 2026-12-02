"""Photo-led door-only derivative. Local geometry/paint; no photo texture sampling."""
from pathlib import Path
import copy,hashlib,importlib.util,io,json,math,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-photo-door11'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
q=load('photo11_resources',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
w=load('photo11_append',ROOT/'ferramentas/soviet_housing/canopy_wings08/build.py')
glb=load('photo11_writer',ROOT/'ferramentas/soviet_housing/balcony_variants06/build.py').glb

def paint():
    rng=np.random.default_rng(1108);h,width=1024,512
    y,x=np.mgrid[0:h,0:width];xx=x/(width-1);yy=1-y/(h-1)
    grain=rng.normal(0,1.2,(h,width));tone=np.zeros((h,width))
    edge=(yy<.10)|((yy>.32)&(yy<.37))|(xx<.10)|(xx>.90)
    for k in range(260):
        px,py=rng.random(2);rx=rng.uniform(.002,.016);ry=rng.uniform(.0005,.004)
        chip=((xx-px)/rx)**2+((yy-py)/ry)**2<1
        tone[chip&edge]-=rng.uniform(32,75)
    dirt=5*(1-yy)**3+1.5*np.sin(yy*28+xx*3)
    base=np.array([204.,196.,177.]);rgb=np.clip(base+grain[:,:,None]+tone[:,:,None]-dirt[:,:,None],0,255).astype('uint8')
    im=Image.fromarray(rgb);buf=io.BytesIO();im.save(buf,format='PNG');return buf.getvalue()

def main():
    target=Path(sys.argv[1]).resolve()
    if target.exists() or target not in [(UNIT/name).resolve() for name in ['finish-a','finish-b']]:raise RuntimeError('Fresh owned finish-a or finish-b required')
    claim=json.loads((UNIT/'claim.json').read_text(encoding='utf-8'))
    assert claim['owner']=='soviet-housing-conversation-video-exterior' and claim['unit']=='balcony-photo-door11'
    for path,h in claim['protected'].items():assert q.sha(path)==h,path
    assert q.sha(claim['reference'])==claim['reference_sha256'];assert q.sha(claim['source_model'])==claim['source_sha256']
    old,binary=q.read(claim['source_model']);doc=copy.deepcopy(old);blob=bytearray(binary)
    roots=doc['scenes'][doc.get('scene',0)]['nodes'];disabled=[]
    for i in roots:
        name=doc['nodes'][i].get('name','')
        if name.startswith('BalconyDoor_') or (name.startswith('balcony_door_') and '_frame_' in name):disabled.append(i)
    assert len(disabled)==40
    doc['scenes'][doc.get('scene',0)]['nodes']=[i for i in roots if i not in disabled];roots=doc['scenes'][doc.get('scene',0)]['nodes']
    payload=paint();blob.extend(b'\0'*(-len(blob)%4));vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(payload)});blob.extend(payload)
    image=len(doc['images']);doc['images'].append({'name':'local_synthesized_door_worn_paint11','mimeType':'image/png','bufferView':vi})
    texture=len(doc['textures']);doc['textures'].append({'source':image})
    paintmat=len(doc['materials']);doc['materials'].append({'name':'door11_warm_worn_paint','pbrMetallicRoughness':{'baseColorFactor':[.28,.265,.235,1],'baseColorTexture':{'index':texture},'metallicFactor':0,'roughnessFactor':.86},'extras':{'scope':'Locally synthesized warm aged paint on door only; no photo pixels or exact wear reconstruction.'}})
    framemat=len(doc['materials']);doc['materials'].append({'name':'door11_warm_frame','pbrMetallicRoughness':{'baseColorFactor':[.29,.27,.23,1],'metallicFactor':0,'roughnessFactor':.84}})
    glassmat=len(doc['materials']);doc['materials'].append({'name':'door11_neutral_glazing_approximation','alphaMode':'BLEND','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[.40,.45,.43,.16],'metallicFactor':0,'roughnessFactor':.12},'extras':{'scope':'Door-only realtime alpha approximation; no physical transmission or invented interior/reflection image.'}})
    added=[];hinges=[]
    def mesh(name,vertices,faces,material,parent=None,paint_uv=False):
        pos=[];normal=[];tangent=[];uvs=[];ix=[]
        for face in faces:
            points=np.array([vertices[i] for i in face],float);n=np.cross(points[1]-points[0],points[2]-points[0]);n/=np.linalg.norm(n)
            axis=int(np.argmax(abs(n)));axes=(2,1) if axis==0 else ((0,2) if axis==1 else (0,1))
            uv=points[:,axes].copy()
            if material==76:uv*=.5
            if paint_uv and axis==2:uv[:,0]=(points[:,0]+.69)/.70;uv[:,1]=points[:,1]/1.92
            e1,e2=points[1]-points[0],points[2]-points[0];a,b=uv[1]-uv[0],uv[2]-uv[0];det=a[0]*b[1]-a[1]*b[0]
            tv=(e1*b[1]-e2*a[1])/det;bv=(e2*a[0]-e1*b[0])/det;tv/=np.linalg.norm(tv);hand=1. if np.dot(np.cross(n,tv),bv)>0 else -1.
            start=len(pos);pos.extend(points);normal.extend([n]*len(points));tangent.extend([list(tv)+[hand]]*len(points));uvs.extend(uv)
            for j in range(1,len(points)-1):ix.extend([start,start+j,start+j+1])
        ap=lambda data,kind,index=False:w.append(doc,blob,data,kind,index)
        primitive={'material':material,'attributes':{'POSITION':ap(pos,'VEC3'),'NORMAL':ap(normal,'VEC3'),'TANGENT':ap(tangent,'VEC4'),'TEXCOORD_0':ap(uvs,'VEC2')},'indices':ap(ix,'SCALAR',True)}
        mi=len(doc['meshes']);doc['meshes'].append({'name':name,'primitives':[primitive]});ni=len(doc['nodes']);doc['nodes'].append({'name':name,'mesh':mi});added.append(name)
        (roots if parent is None else doc['nodes'][parent]['children']).append(ni)
    def box(name,bounds,material,parent=None,paint_uv=False):
        x0,y0,z0,x1,y1,z1=bounds;assert x1>x0 and y1>y0 and z1>z0
        vertices=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        mesh(name,vertices,[(1,2,6,5),(4,7,3,0),(3,7,6,2),(4,0,1,5),(5,6,7,4),(0,3,2,1)],material,parent,paint_uv)
    def cylinder(name,start,end,radius,material,parent):
        start=np.array(start,float);end=np.array(end,float);axis=end-start;axis/=np.linalg.norm(axis);up=np.array([0.,1.,0.]);u=np.cross(axis,up);u/=np.linalg.norm(u);v=np.cross(axis,u)
        vertices=[]
        for center in [start,end]:
            vertices.extend([center+radius*(math.cos(j*math.tau/12)*u+math.sin(j*math.tau/12)*v) for j in range(12)])
        faces=[]
        for j in range(12):k=(j+1)%12;faces.append((j,k,12+k,12+j))
        # Outward caps, triangulated without degenerate fan corners.
        for ring,reverse in [(0,True),(12,False)]:
            for j in range(1,11):
                face=(ring,ring+j,ring+j+1);faces.append(tuple(reversed(face)) if reverse else face)
        mesh(name,vertices,faces,material,parent)
    for floor in range(1,5):
        base=.55+floor*2.7;y=base+.18
        for side,c in [('left',-8.),('right',8.)]:
            prefix=f'balcony_door11_{floor}_{side}'
            for suffix,lo,hi in [('left',c-.58,c-.42),('right',c+.42,c+.58)]:box(prefix+'_infill_'+suffix,(lo,y,4.2,hi,base+2.16,4.5),76)
            for suffix,lo,hi in [('left',c-.42,c-.365),('right',c+.365,c+.42)]:box(prefix+'_frame_jamb_'+suffix,(lo,y,4.17,hi,base+2.16,4.53),framemat)
            box(prefix+'_frame_head',(c-.365,base+2.11,4.17,c+.365,base+2.16,4.53),framemat)
            box(prefix+'_frame_threshold',(c-.365,y-.018,4.17,c+.365,y,4.53),framemat)
            hinge=len(doc['nodes']);doc['nodes'].append({'name':f'BalconyDoorPhoto11_{floor}_{side}','translation':[c+.335,y,4.23],'children':[]});roots.append(hinge);hinges.append(hinge)
            def leaf(label,bounds,mat=paintmat):box(prefix+'_leaf_'+label,bounds,mat,hinge,mat==paintmat)
            leaf('left_stile',(-.69,.015,-.025,-.625,1.92,.025));leaf('right_stile',(-.055,.015,-.025,.01,1.92,.025))
            leaf('bottom_rail',(-.625,.015,-.025,-.055,.14,.025));leaf('top_rail',(-.625,1.825,-.025,-.055,1.92,.025))
            leaf('middle_rail',(-.625,.66,-.025,-.055,.735,.025))
            leaf('recessed_lower_panel',(-.625,.14,-.012,-.055,.66,.012))
            # Fine molding on both existing door faces, not an invented room/side window.
            for face,sgn in [('front',1),('back',-1)]:
                outer=[(-.625,.14,sgn*.025),(-.055,.14,sgn*.025),(-.055,.66,sgn*.025),(-.625,.66,sgn*.025)]
                inner=[(-.607,.158,sgn*.012),(-.073,.158,sgn*.012),(-.073,.642,sgn*.012),(-.607,.642,sgn*.012)]
                faces=[(j,(j+1)%4,4+(j+1)%4,4+j) for j in range(4)]
                if sgn<0:faces=[tuple(reversed(f)) for f in faces]
                mesh(prefix+'_leaf_'+face+'_panel_molding',outer+inner,faces,paintmat,hinge,True)
                z0,z1=(.025,.033) if sgn==1 else (-.033,-.025)
                leaf(face+'_handle_plate',(-.679,.81,z0,-.641,.88,z1),4)
                cylinder(prefix+'_leaf_'+face+'_handle_stem',(-.660,.845,sgn*.033),(-.660,.845,sgn*.060),.010,4,hinge)
                cylinder(prefix+'_leaf_'+face+'_handle_lever',(-.660,.845,sgn*.060),(-.560,.845,sgn*.060),.010,4,hinge)
            leaf('upper_glass',(-.625,.735,-.006,-.055,1.825,.006),glassmat)
    ap=lambda data,kind:w.append(doc,blob,data,kind)
    times=ap([0.,1.],'SCALAR');s=math.sqrt(.5);rot=ap([[0,0,0,1],[0,-s,0,s]],'VEC4')
    doc['animations']=[{'name':'BalconyDoorsOpen','samplers':[{'input':times,'output':rot,'interpolation':'LINEAR'}],'channels':[{'sampler':0,'target':{'node':i,'path':'rotation'}} for i in hinges]}]
    blob.extend(b'\0'*(-len(blob)%4));doc['buffers'][0]['byteLength']=len(blob);data=glb(doc,blob);target.mkdir();model=target/'shell_photo_door.glb'
    with model.open('xb') as f:f.write(data)
    q.resource_check(model)
    manifest={'model':str(model),'sha256':q.sha(model),'reference':claim['reference'],'reference_sha256':claim['reference_sha256'],'leaf_width':.70,'leaf_height':1.905,'outer_frame_width':.84,'door_only':True,'disabled_roots':disabled,'new_parts':added,'hinges':hinges,'local_paint_sha256':hashlib.sha256(payload).hexdigest(),'scope':claim['scope'],'appearance_approval':False,'campaign_integration':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2,ensure_ascii=False)
    print('PHOTO_DOOR11_BUILT',q.sha(model),'newparts',len(added))
if __name__=='__main__':main()
