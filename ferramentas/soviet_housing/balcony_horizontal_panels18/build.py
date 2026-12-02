"""Lower timber infill only: broad horizontal boards, coherent perimeter, own finish."""
from pathlib import Path
import copy,hashlib,importlib.util,io,json,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-horizontal-panels18'
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);assert s and s.loader
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
q=load('panels18_resources',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
a=load('panels18_append',ROOT/'ferramentas/soviet_housing/canopy_wings08/build.py').append
glb=load('panels18_glb',ROOT/'ferramentas/soviet_housing/balcony_variants06/build.py').glb

def main():
    target=Path(sys.argv[1]).resolve()
    if target.exists() or target not in [(UNIT/n).resolve() for n in ['candidate','repeat']]:raise RuntimeError('Fresh owned candidate/repeat required')
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for p,h in claim['protected'].items():assert q.sha(p)==h,p
    source,binary=q.read(claim['source_variant']);assert q.sha(claim['source_variant'])==claim['source_sha256'];d=copy.deepcopy(source);blob=bytearray(binary)
    roots=d['scenes'][d.get('scene',0)]['nodes'];removed=[i for i in roots if d['nodes'][i]['name'] in ['lower_front','lower_side_-1','lower_side_1']];assert len(removed)==3
    roots[:]=[i for i in roots if i not in removed]
    # Already-local photographic grain; no user-reference pixels and no download.
    scan=ROOT/'assets/residential_quality/textures/wood_planks';provenance=json.loads((ROOT/'output/soviet-housing-video-exterior/review-65/balcony-painted-wood13/claim.json').read_text())['wood_provenance']['maps'];images={}
    for key,file in [('diffuse','wood_planks_diff_1k.jpg'),('normal_opengl','wood_planks_nor_gl_1k.jpg'),('roughness','wood_planks_rough_1k.jpg')]:
        p=scan/file;assert q.sha(p)==provenance[key]['sha256']
        with Image.open(p) as im:im.load();images[key]=np.asarray(im.convert('RGB').crop((95,270,925,370)).resize((1024,128),Image.Resampling.LANCZOS),dtype=float)
    raw=images['diffuse'];lum=raw@np.array([.2126,.7152,.0722]);detail=np.clip((lum-lum.mean())*1.15,-17,17)
    # Opaque, calmer board finish: no stamped chips and no exposed perimeter loss.
    color=np.clip(np.array([190.,180.,157.])[None,None,:]+detail[:,:,None]*np.array([1.,.95,.83]),0,255)
    normal=images['normal_opengl']/255*2-1;normal[:,:,:2]*=.18;normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    rough=np.clip(.79+(images['roughness'][:,:,0]/255-.86)*.2,.70,.88)
    payloads={'basecolor':np.uint8(np.rint(color)),'normal':np.uint8(np.rint((normal*.5+.5)*255)),'orm':np.dstack([np.full((128,1024),255,np.uint8),np.uint8(np.rint(rough*255)),np.zeros((128,1024),np.uint8)])}
    texture_ids={};texture_hashes={}
    for name,arr in payloads.items():
        buf=io.BytesIO();Image.fromarray(arr).save(buf,format='PNG');rawbytes=buf.getvalue();texture_hashes[name]=hashlib.sha256(rawbytes).hexdigest()
        blob.extend(b'\0'*(-len(blob)%4));vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(rawbytes)});blob.extend(rawbytes)
        ii=len(d['images']);d['images'].append({'name':'panels18_'+name,'mimeType':'image/png','bufferView':vi});ti=len(d['textures']);d['textures'].append({'source':ii});texture_ids[name]=ti
    material=len(d['materials']);d['materials'].append({'name':'panels18_quiet_painted_timber','pbrMetallicRoughness':{'baseColorFactor':[.38,.37,.35,1],'baseColorTexture':{'index':texture_ids['basecolor']},'metallicFactor':0,'roughnessFactor':1,'metallicRoughnessTexture':{'index':texture_ids['orm']}},'normalTexture':{'index':texture_ids['normal'],'scale':.5},'extras':{'scope':'Lower horizontal boards only, opaque calmer painted finish, local project grain. Not exact copy of frame finish, no user photograph used as texture.'}})
    trim=next(i for i,m in enumerate(d['materials']) if m['name']=='coherent15_painted_wood')
    flat=len(d['materials']);m=copy.deepcopy(d['materials'][material]);m['name']='panels18_board_edge';m.pop('normalTexture');d['materials'].append(m)
    parts=[]
    def prism(name,ring,axis,lo,hi,mat,grain):
        points=[]
        for end in [lo,hi]:
            for y,z in ring:points.append([end,y,z] if axis==0 else [z,y,end])
        count=len(ring);faces=[list(reversed(range(count))),list(range(count,2*count))]+[[i,(i+1)%count,(i+1)%count+count,i+count] for i in range(count)]
        center=np.asarray(points).mean(0);groups={}
        for face in faces:
            xyz=np.asarray([points[i] for i in face],dtype='<f4').astype(float);n=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]);n/=np.linalg.norm(n)
            if np.dot(n,xyz.mean(0)-center)<0:xyz=xyz[::-1];n=-n
            isedge=np.max(abs(n))<.9999;which=flat if mat==material and isedge else mat
            for j in range(1,len(xyz)-1):
                p=xyz[[0,j,j+1]];plane=[k for k in range(3) if k!=int(np.argmax(abs(n)))];long=grain if grain in plane else max(plane,key=lambda k:np.ptp(xyz[:,k]));across=next(k for k in plane if k!=long)
                low=np.asarray(points).min(0);high=np.asarray(points).max(0)
                if mat==trim:
                    uv=np.column_stack([.502+.245*(p[:,across]-low[across])/max(high[across]-low[across],1e-12),.999-.498*(p[:,long]-low[long])/max(high[long]-low[long],1e-12)])
                else:uv=np.column_stack([(p[:,long]-low[long])/max(high[long]-low[long],1e-12),(high[across]-p[:,across])/max(high[across]-low[across],1e-12)])
                e1,e2=p[1]-p[0],p[2]-p[0];du,dv=uv[1]-uv[0],uv[2]-uv[0];det=du[0]*dv[1]-du[1]*dv[0];assert abs(det)>1e-16
                tv=(e1*dv[1]-e2*du[1])/det;bv=(e2*du[0]-e1*dv[0])/det;t=tv-n*np.dot(n,tv);t/=np.linalg.norm(t);hand=1 if np.dot(np.cross(n,t),bv)>0 else -1
                groups.setdefault(which,[]).append((p,np.tile(n,(3,1)),uv,np.tile([*t,hand],(3,1))))
        primitives=[]
        for which,tri in groups.items():
            vals=[np.concatenate([t[i] for t in tri]) for i in range(4)];attrs={key:a(d,blob,value,kind) for key,value,kind in zip(['POSITION','NORMAL','TEXCOORD_0','TANGENT'],vals,['VEC3','VEC3','VEC2','VEC4'])}
            primitives.append({'material':which,'attributes':attrs,'indices':a(d,blob,np.arange(len(tri)*3),'SCALAR',True)})
        mi=len(d['meshes']);d['meshes'].append({'name':name,'primitives':primitives});ni=len(d['nodes']);d['nodes'].append({'name':name,'mesh':mi});roots.append(ni);pts=np.asarray(points);parts.append({'name':name,'bounds':[pts.min(0).tolist(),pts.max(0).tolist()],'grain_axis':grain})
    def box(name,bounds,grain):
        x0,y0,z0,x1,y1,z1=bounds;prism(name,[(y0,z0),(y1,z0),(y1,z1),(y0,z1)],0,x0,x1,trim,grain)
    # Four lower posts continue the exact existing upper-jamb footprint to the slab.
    for side in [-1,1]:
        x0,x1=(1.068,1.132) if side==1 else (-1.132,-1.068)
        box('panels18_front_post_'+str(side),(x0,.18,5.29,x1,.85,5.35),1)
        box('panels18_wall_post_'+str(side),(x0,.18,4.51,x1,.85,4.56),1)
        box('panels18_side_bottom_'+str(side),(x0,.18,4.56,x1,.225,5.29),2)
    box('panels18_front_bottom',(-1.068,.18,5.29,1.068,.225,5.35),0)
    for index in range(3):
        y0=.225+index*(.85-.225)/3;y1=.225+(index+1)*(.85-.225)/3
        ring=[(y0,5.30),(y1,5.30),(y1,5.328),(y1-.002,5.33),(y0+.002,5.33),(y0,5.328)]
        prism('panels18_front_board_'+str(index),ring,0,-1.068,1.068,material,0)
        for side in [-1,1]:
            back,front=(1.08,1.112) if side==1 else (-1.08,-1.112)
            ring=[(y0,back),(y1,back),(y1,front-side*.002),(y1-.002,front),(y0+.002,front),(y0,front-side*.002)]
            prism('panels18_side_'+str(side)+'_board_'+str(index),ring,2,4.56,5.29,material,2)
    assert len(parts)==16
    blob.extend(b'\0'*(-len(blob)%4));d['buffers'][0]['byteLength']=len(blob);target.mkdir();path=target/'glazed_slide4.glb'
    with path.open('xb') as f:f.write(glb(d,blob))
    q.resource_check(path)
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'sha256':q.sha(path),'source_sha256':claim['source_sha256'],'removed_panel_nodes':removed,'new_parts':parts,'texture_hashes':texture_hashes,'grain_source':'Existing wood_planks (Amal Kumar/Poly Haven), CC0 declared in project. Opaque calm paint authored locally; no reference pixels.','appearance_approval':False},f,indent=2)
    print('PANELS18_BUILT',q.sha(path))
if __name__=='__main__':main()
