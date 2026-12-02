"""Realism material pass on the exact retained ten-floor GLB.
Local sources only. Positions/topology/normals/UVs stay byte-identical.
Only selected tangent W values are repaired before adding normal maps.
"""
from pathlib import Path
import argparse,copy,hashlib,io,json,struct
import numpy as np
from PIL import Image,ImageFilter
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial_10_andares.glb'
SOURCE_SHA='8913614de97f8cfb7acfbddb2db9b6fa16322b313d25966331f33ebee0ab68dc'
OUTROOT=ROOT/'output/commercial-office-tower/revision-04'
COATS={'FacadePier':(.19,.20,.20),'FacadeRidge':(.29,.30,.30),'FacadeTrim':(.22,.23,.23)}
ALLOWED=set(COATS)|{'FacadeGlass','CornerGlass','FacadeMullion','CornerMullion'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def parse(raw):
    magic,version,length=struct.unpack_from('<4sII',raw);assert magic==b'glTF' and version==2 and length==len(raw)
    n,kind=struct.unpack_from('<I4s',raw,12);assert kind==b'JSON';doc=json.loads(raw[20:20+n]);size,kind=struct.unpack_from('<I4s',raw,20+n);assert kind==b'BIN\0';binary=raw[28+n:28+n+size]
    return doc,binary

def values(doc,binary,index):
    a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']];types={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4};width=types[a['type']]
    dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];size=np.dtype(dt).itemsize
    start=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',width*size)
    return np.ndarray((a['count'],width),dtype=dt,buffer=binary,offset=start,strides=(stride,size)).copy()

def repair_w(doc,binary):
    selected=[];other=set()
    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            name=doc['materials'][p['material']]['name'];aid=p['attributes'].get('TANGENT')
            if name in COATS:selected.append(p)
            elif aid is not None:other.add(aid)
    ids={p['attributes']['TANGENT'] for p in selected};assert not ids&other,'Shared protected tangent accessor'
    total=bad=direction_bad=0
    for p in selected:
        at=p['attributes'];xyz=values(doc,binary,at['POSITION']);uv=values(doc,binary,at['TEXCOORD_0']);norm=values(doc,binary,at['NORMAL']);t=values(doc,binary,at['TANGENT']);ix=values(doc,binary,p['indices']).reshape(-1,3)
        for tri in ix:
            e1=xyz[tri[1]]-xyz[tri[0]];e2=xyz[tri[2]]-xyz[tri[0]];d1=uv[tri[1]]-uv[tri[0]];d2=uv[tri[2]]-uv[tri[0]];det=d1[0]*d2[1]-d1[1]*d2[0]
            if abs(det)<1e-14:raise ValueError('Degenerate normal-map UV')
            u=(e1*d2[1]-e2*d1[1])/det;v=(e2*d1[0]-e1*d2[0])/det
            for k in tri:
                tangent=t[k,:3];n=norm[k];expected=u-n*np.dot(n,u);expected/=np.linalg.norm(expected)
                if np.dot(tangent,expected)<.9999:direction_bad+=1
                if np.dot(np.cross(n,tangent),v)*t[k,3]<=0:bad+=1
                total+=1
    assert direction_bad==0 and bad in (0,total),'Unclassified tangent frame defect'
    data=bytearray(binary);offsets=[]
    if bad:
        for aid in sorted(ids):
            a=doc['accessors'][aid];v=doc['bufferViews'][a['bufferView']];start=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',16)
            for i in range(a['count']):
                off=start+i*stride+12;w=struct.unpack_from('<f',data,off)[0];assert abs(w)==1;struct.pack_into('<f',data,off,-w);offsets.append(off)
    return data,{'indexed_corners_checked':total,'wrong_w_before':bad,'bad_direction':direction_bad,'accessors':sorted(ids),'w_float_offsets':offsets}

def png(array,mode='RGB'):
    stream=io.BytesIO();Image.fromarray(np.asarray(array,dtype=np.uint8),mode=mode).save(stream,format='PNG',compress_level=6);return stream.getvalue()
def srgb(linear):return np.where(linear<=.0031308,linear*12.92,1.055*np.power(linear,1/2.4)-.055)

def weathered_coats(doc,data,embed,grain):
    """Append a separate material/UV channel per retained coating batch.
    The local atlas adds bounded colour variation at existing edges only.
    It is authored wear, not image-derived RGB, measured dirt or displacement.
    """
    records=[]
    for mi,mesh in enumerate(doc['meshes']):
        for primitive in mesh['primitives']:
            original=doc['materials'][primitive['material']];name=original['name']
            if name not in COATS:continue
            pos=values(doc,data,primitive['attributes']['POSITION']);norm=values(doc,data,primitive['attributes']['NORMAL'])
            lo=float(pos[:,1].min());hi=float(pos[:,1].max());height=hi-lo
            assert height>0
            u=np.where(np.abs(norm[:,2])>=np.abs(norm[:,0]),pos[:,0],-pos[:,2])
            uv=np.stack([(u+14)/28,1-(pos[:,1]-lo)/height],axis=1).astype('<f4')
            while len(data)%4:data.append(0)
            offset=len(data);payload=uv.tobytes();data.extend(payload)
            view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(payload),'target':34962})
            accessor=len(doc['accessors']);doc['accessors'].append({'bufferView':view,'componentType':5126,'count':len(uv),'type':'VEC2'})
            primitive['attributes']['TEXCOORD_1']=accessor
            width,height_px=2048,1024
            xx=np.linspace(-14,14,width)[None,:];yy=np.linspace(hi,lo,height_px)[:,None]
            gx=np.mod(np.rint((xx+.7)*1024).astype(int),1024);gy=np.mod(np.rint((yy+.3)*1024).astype(int),1024)
            fine=grain[gy,gx]
            # Narrow aperiodic trails; avoid broad clouds/camouflage or uniform black seams.
            phase=mi*.731
            stripes=np.clip(.55+.25*np.sin(xx*13.7+phase)+.17*np.sin(xx*31.13+phase*1.7),0,1)**7
            if name=='FacadePier':
                edge=np.exp(-np.maximum(yy-lo,0)/.23)
                if hi<7:edge=np.maximum(edge,.55*np.exp(-np.abs(yy-.48)/.12))
                dirt=.025*stripes*edge
            else:
                edge=np.exp(-(hi-yy)/max(min((hi-lo)*.2,.08),.015))
                dirt=.055*stripes*edge
            # A few fine colour-only flecks are deterministic and spatially bounded.
            rng=np.random.default_rng(40400+mi);speck=np.zeros((height_px,width),dtype=np.float32)
            for _ in range(200):
                x=int(rng.integers(0,width));y=int(rng.integers(0,height_px));speck[y:y+2,x:x+1]=float(rng.uniform(.012,.055))
            variation=np.clip(1+fine-dirt-speck,.84,1.06)
            linear=np.asarray(COATS[name])[None,None,:]*variation[...,None]
            tid=embed(mesh['name']+'_finish',png(np.uint8(np.rint(srgb(np.clip(linear,0,1))*255))))
            material=copy.deepcopy(original);material['name']=mesh['name']+'_finish'
            material['extras']={'origin_material':name,'role':'locally authored coating microvariation; edge wear colour only'}
            material['pbrMetallicRoughness']['baseColorTexture']={'index':tid,'texCoord':1}
            primitive['material']=len(doc['materials']);doc['materials'].append(material)
            records.append({'mesh':mi,'mesh_name':mesh['name'],'origin_material':name,'new_material':primitive['material'],'new_uv_accessor':accessor,'atlas_texture':tid,'atlas_size':[width,height_px],'authored_colour_multiplier_min':float(variation.min()),'authored_colour_multiplier_max':float(variation.max())})
    return records

def build(out):
    out=out.resolve();out.relative_to(OUTROOT)
    if out.exists():raise FileExistsError(out)
    own=json.loads((ROOT/'ferramentas/commercial_office_tower/ownership.json').read_text(encoding='utf8'))
    if own['owner']!='commercial-tower-20261117-current' or own['state']!='delivered':raise RuntimeError('Foreign/released owner')
    assert sha(SOURCE)==SOURCE_SHA
    provenance=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
    record=next(x for x in provenance['assets'] if x['asset_id']=='white_plaster_02');sources={}
    for role,rec in record['maps'].items():
        path=ROOT/rec['path'];assert sha(path)==rec['sha256'];im=Image.open(path);im.load();sources[role]={'path':rec['path'],'sha256':rec['sha256'],'license':record['license'],'author':record['authors']}
    diffuse=np.asarray(Image.open(ROOT/record['maps']['diffuse']['path']).convert('L'),dtype=float)/255
    smooth=np.asarray(Image.fromarray(np.uint8(diffuse*255)).filter(ImageFilter.GaussianBlur(8)),dtype=float)/255
    high=diffuse-smooth;high=(high-high.mean())/max(high.std(),1e-8);grain=np.clip(high*.018,-.055,.055)
    rough=np.asarray(Image.open(ROOT/record['maps']['roughness']['path']).convert('L'),dtype=float)/255
    r=np.clip(.92+(rough-rough.mean())*.55,.76,1)
    arm=np.stack([np.ones_like(r),r,np.zeros_like(r)],axis=-1)
    normal=np.asarray(Image.open(ROOT/record['maps']['normal_opengl']['path']).convert('RGB'))
    doc,binary=parse(SOURCE.read_bytes());base_doc=copy.deepcopy(doc);data,frame=repair_w(doc,binary)
    out.mkdir(parents=True);texture_dir=out/'textures';texture_dir.mkdir()
    doc.setdefault('images',[]);doc.setdefault('textures',[]);doc.setdefault('samplers',[])
    sampler=len(doc['samplers']);doc['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497})
    payloads={}
    def embed(name,raw):
        decoded=Image.open(io.BytesIO(raw));decoded.load();path=texture_dir/(name+'.png');path.write_bytes(raw)
        while len(data)%4:data.append(0)
        off=len(data);data.extend(raw);view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(raw)})
        image=len(doc['images']);doc['images'].append({'name':name,'mimeType':'image/png','bufferView':view})
        tid=len(doc['textures']);doc['textures'].append({'sampler':sampler,'source':image})
        payloads[name]={'path':str(path),'sha256':sha(path),'image':image,'texture':tid,'width':decoded.width,'height':decoded.height}
        return tid
    orm=embed('coating_roughness_linear_G',png(np.uint8(np.rint(arm*255))))
    ntex=embed('coating_normal_OpenGL',png(normal))
    changed=[]
    for m in doc['materials']:
        name=m['name'];p=m.setdefault('pbrMetallicRoughness',{})
        if name in COATS:
            linear=np.clip(np.asarray(COATS[name])[None,None,:]*(1+grain[...,None]),0,1)
            albedo=embed(name+'_albedo_sRGB',png(np.uint8(np.rint(srgb(linear)*255))))
            p['baseColorFactor']=[1,1,1,1];p['baseColorTexture']={'index':albedo,'texCoord':0};p['metallicFactor']=0
            p['roughnessFactor']={'FacadePier':.73,'FacadeRidge':.62,'FacadeTrim':.70}[name];p['metallicRoughnessTexture']={'index':orm,'texCoord':0}
            m['normalTexture']={'index':ntex,'texCoord':0,'scale':.08};changed.append(name)
        elif name in ('FacadeGlass','CornerGlass'):
            col=[.16,.23,.23,.70] if name=='FacadeGlass' else [.18,.25,.25,.70]
            p.update({'baseColorFactor':col,'metallicFactor':0,'roughnessFactor':.11});changed.append(name)
        elif name in ('FacadeMullion','CornerMullion'):
            p.update({'baseColorFactor':[.085,.105,.105,1],'metallicFactor':.55,'roughnessFactor':.34});changed.append(name)
    assert set(changed)==ALLOWED
    wear=weathered_coats(doc,data,embed,grain)
    doc['buffers'][0]['byteLength']=len(data)
    while len(data)%4:data.append(0)
    js=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode('utf8');js+=b' '*((-len(js))%4)
    raw=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(data))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data
    model=out/'edificio_comercial_realismo.glb';model.write_bytes(raw)
    meta=json.loads(SOURCE.with_suffix('.asset.json').read_text(encoding='utf8'))
    meta.update({'revision_id':'04','label':'Edifício comercial — acabamento realista para avaliação','sha256':sha(model),'model_path':str(model),'source_builder':'ferramentas/commercial_office_tower/build_v4.py','authoring_source':'GLB03 geometry + local deterministic material/shading recipe; v3 blend retained separately','base_model_sha256':SOURCE_SHA,'images':len(doc['images']),'changed_materials':changed,'material_sources':sources,'texture_payloads':payloads,'tangent_w_repair':frame,'style_reference':'references/commercial_office_tower/finish-detail/193673a5_image.png','method':'local material-only GLB derivative; source geometry, UV and topology unchanged; selected W-only shading repair','limitations':['Visual realism is for user review, not a claim of physical calibration.','Micrograin reuses verified local CC0 plaster as an artistic coating approximation, not a scan of this building.','Reference photo is not pasted on surfaces; shadows/reflections are not baked into albedo.','Glazing remains a real-time alpha approximation, not physical refraction.','Interior and rooftop equipment geometry/materials outside declared facade roles stay unchanged.','No Godot import, collision, character traversal or gameplay integration; central pause preserved.']})
    meta.update({'materials':len(doc['materials']),'local_coating_atlases':wear,'preserved_UV0':True,'added_UV1':'coating albedo only; normal/roughness continue UV0','physical_relief_added':False})
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    (out/'build.json').write_text(json.dumps({'sha256':sha(model),'base_sha256':SOURCE_SHA,'geometry_preserved':True,'changed_materials':changed,'sources':sources,'textures':payloads,'frame_repair':frame,'recipe_sha256':sha(Path(__file__))},ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'model':str(model),'sha256':sha(model),'bytes':len(raw),'images':len(doc['images']),'changed_materials':changed,'indexed_corners_checked':frame['indexed_corners_checked'],'w_values_repaired':len(frame['w_float_offsets'])},ensure_ascii=False))
    return model
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();build(args.out)
