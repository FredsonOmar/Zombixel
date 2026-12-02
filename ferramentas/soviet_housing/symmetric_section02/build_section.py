"""Local symmetric section; source-reusing GLB repack. Outputs only fresh raw builds."""
from pathlib import Path
import sys, json, hashlib, struct, copy, io
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing/khrushchyovka_section01'))
import caps
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/symmetric-section02'

def main():
 target=Path(sys.argv[1]).resolve(); raw=(UNIT/'raw').resolve()
 if not target.is_relative_to(raw) or target==raw or target.exists(): raise ValueError('fresh raw directory required')
 claim=json.loads((UNIT/'claim.json').read_text()); assert claim['owner']=='soviet-housing-conversation-video-exterior'
 source=Path(claim['source_model']); data=source.read_bytes(); assert hashlib.sha256(data).hexdigest()==claim['source_sha256']
 doc,original=caps._read(data); blob=bytearray(original); src=copy.deepcopy(doc['meshes']); doc['nodes']=[]; doc['scenes']=[{'nodes':[]}];doc['scene']=0
 for k in ('animations','skins','cameras'):doc.pop(k,None)
 inv=[]
 def node(name,mesh,translation=None):
  n={'name':name,'mesh':mesh}
  if translation:n['translation']=translation
  doc['scenes'][0]['nodes'].append(len(doc['nodes']));doc['nodes'].append(n);inv.append({'node':name,'mesh':mesh,'translation':translation or [0,0,0]})
 def arr(v,typ,target):
  v=np.asarray(v,dtype='<u4' if typ=='SCALAR' else '<f4');blob.extend(b'\0'*(-len(blob)%4));off=len(blob);blob.extend(v.tobytes());vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':v.nbytes,'target':target});a={'bufferView':vi,'componentType':5125 if typ=='SCALAR' else 5126,'count':len(v),'type':typ}
  if typ=='VEC3' and target==34962:a.update(min=v.min(axis=0).tolist(),max=v.max(axis=0).tolist())
  i=len(doc['accessors']);doc['accessors'].append(a);return i
 def box(name,bounds,mat):
  x0,y0,z0,x1,y1,z1=bounds
  if min(x1-x0,y1-y0,z1-z0)<=0:raise ValueError(name)
  faces=[([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],(1,0,0)), ([(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),(x0,y0,z0)],(-1,0,0)), ([(x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0)],(0,1,0)), ([(x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1)],(0,-1,0)), ([(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(x0,y0,z1)],(0,0,1)), ([(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],(0,0,-1))]
  p=[];n=[];uv=[];tangents=[];idx=[]
  for verts,norm in faces:
   a=len(p);p.extend(verts);n.extend([norm]*4)
   xyz=np.asarray(verts,dtype=float)
   axes=(2,1) if abs(norm[0])>.5 else ((0,2) if abs(norm[1])>.5 else (0,1))
   local_uv=xyz[:,axes]*.5;uv.extend(local_uv.tolist())
   e1=xyz[1]-xyz[0];e2=xyz[2]-xyz[0];d1=local_uv[1]-local_uv[0];d2=local_uv[2]-local_uv[0];det=d1[0]*d2[1]-d1[1]*d2[0]
   tangent=(e1*d2[1]-e2*d1[1])/det;bitangent=(e2*d1[0]-e1*d2[0])/det
   tangent/=np.linalg.norm(tangent);handedness=1.0 if np.dot(np.cross(norm,tangent),bitangent)>0 else -1.0
   tangents.extend([list(tangent)+[handedness]]*4)
   idx.extend([a,a+1,a+2,a,a+2,a+3])
  uv_accessor=arr(uv,'VEC2',34962)
  prim={'attributes':{'POSITION':arr(p,'VEC3',34962),'NORMAL':arr(n,'VEC3',34962),'TANGENT':arr(tangents,'VEC4',34962),'TEXCOORD_0':uv_accessor,'TEXCOORD_1':uv_accessor},'indices':arr(idx,'SCALAR',34963),'material':mat}
  mesh=len(doc['meshes']);doc['meshes'].append({'name':name,'primitives':[prim]});node(name,mesh)
 mats={m.get('name'):i for i,m in enumerate(doc['materials'])}
 frame=mats['primary_window_white_frames'];glass=mats['primary_window_glazing_1'];concrete=mats['exposed_concrete'];roof=mats['roof_membrane']
 # Reuse the existing mineral microstructure and physical maps, not the old
 # whole-building repair atlas on every new box. Neutral palette is an artistic
 # material proposal for this NEW facade; the original facade stays untouched.
 original_texture=doc['textures'][0];image_record=doc['images'][original_texture['source']];image_view=doc['bufferViews'][image_record['bufferView']]
 payload=original[image_view.get('byteOffset',0):image_view.get('byteOffset',0)+image_view['byteLength']]
 with Image.open(io.BytesIO(payload)) as image:
  pixels=np.asarray(image.convert('RGB'),dtype=float)
 gray=pixels.mean(axis=2);detail=(gray-gray.mean())*.8
 neutral=np.clip(detail[:,:,None]+np.array([132.,133.,127.]),0,255).astype('uint8')
 output=io.BytesIO();Image.fromarray(neutral).save(output,format='PNG');image_bytes=output.getvalue()
 blob.extend(b'\0'*(-len(blob)%4));view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(image_bytes)});blob.extend(image_bytes)
 image_index=len(doc['images']);doc['images'].append({'name':'symmetric_mineral_neutral_derivative','mimeType':'image/png','bufferView':view})
 texture=copy.deepcopy(original_texture);texture['source']=image_index;texture_index=len(doc['textures']);doc['textures'].append(texture)
 material=copy.deepcopy(doc['materials'][mats['exposed_aggregate_facade']]);material['name']='symmetric_mineral_facade';material['pbrMetallicRoughness']['baseColorTexture']={'index':texture_index,'texCoord':0};material['pbrMetallicRoughness']['baseColorFactor']=[.45,.45,.45,1]
 material['extras']={'scope':'New symmetric exterior only; existing mineral texture desaturated and neutralized, original normal/roughness retained. All maps share projected world-scale UV0; not measured physical material or pixels from reference.'}
 wall=len(doc['materials']);doc['materials'].append(material)
 # Analytic neutral panel, explicitly authored not photo-derived.
 panel=len(doc['materials']);doc['materials'].append({'name':'analytic_cream_balcony_panels','pbrMetallicRoughness':{'baseColorFactor':[0.72,0.71,0.65,1],'roughnessFactor':0.85,'metallicFactor':0}})
 def rear_window(f,x,y):
  box(f'rear_window_{f}_{x}_glass',(x-.55,y+.82,-4.3,x+.55,y+2.13,-4.27),glass)
  for dx in (-.555,.555):box(f'rear_window_{f}_{x}_frame_{dx}',(x+dx-.025,y+.79,-4.51,x+dx+.025,y+2.16,-4.43),frame)
  for yy in (y+.815,y+2.135):box(f'rear_window_{f}_{x}_horizontal_{yy}',(x-.53,yy-.025,-4.51,x+.53,yy+.025,-4.43),frame)
 box('foundation_core',(-10.5,0,-4.5,10.5,.55,4.2),wall)
 box('foundation_front_left',(-10.5,0,4.2,-.78,.55,4.5),wall)
 box('foundation_front_right',(.78,0,4.2,10.5,.55,4.5),wall)
 # Front/rear walls: per-floor piers, sill/header, physically open apertures.
 slots=[-9,-6,-3,0,3,6,9]
 for f in range(5):
  y=.55+2.7*f
  for side,z0,z1 in [('front',4.20,4.5),('rear',-4.5,-4.2)]:
   holes=[]
   for x in slots:
    if side=='front' and f==0 and x==0: holes.append((x-.78,x+.78,0,2.11));continue
    holes.append((x-.58,x+.58,y+.79,y+2.16))
   # Ground door starts at base, through foundation separately; its geometry itself closes passage.
   prev=-10.5
   for j,(lo,hi,low,high) in enumerate(holes):
    if lo>prev:box(f'wall_{side}_{f}_pier_{j}',(prev,y,z0,lo,y+2.7,z1),wall)
    if low>y:box(f'wall_{side}_{f}_sill_{j}',(lo,y,z0,hi,low,z1),wall)
    if high<y+2.7:box(f'wall_{side}_{f}_header_{j}',(lo,high,z0,hi,y+2.7,z1),wall)
    prev=hi
   box(f'wall_{side}_{f}_pier_end',(prev,y,z0,10.5,y+2.7,z1),wall)
  for x in slots:
   if f==0 and x==0:
    rear_window(f,x,y)
    continue
   # Corrected first window source meshes, glazing primitives are selected by material.
   side='center' if x==0 else ('left' if x<0 else 'right')
   for mi in list(range(124,134)):
    node(f'window_{f}_{side}_{abs(x)}_{src[mi]["name"]}',mi,[x-7.5,2.7*(f-1),0])
   for mi in (36,37):
    prim=copy.deepcopy(src[mi]['primitives'][1]); mm=len(doc['meshes']);doc['meshes'].append({'name':'reused_first_window_glazing','primitives':[prim]});node(f'window_{f}_{side}_{abs(x)}_glass_{mi}',mm,[x-7.5,2.7*(f-1),0])
   # rear window: simple exterior glazing and surrounding frame
   rear_window(f,x,y)
 # sides, roof.
 for side,x0,x1 in [('left',-10.5,-10.2),('right',10.2,10.5)]:box('end_'+side,(x0,.55,-4.2,x1,14.05,4.2),wall)
 box('flat_roof',(-10.5,14.05,-4.5,10.5,14.25,4.5),roof)
 for name,b in [('front',(-10.5,14.25,4.25,10.5,14.47,4.5)),('rear',(-10.5,14.25,-4.5,10.5,14.47,-4.25)),('left',(-10.5,14.25,-4.25,-10.25,14.47,4.25)),('right',(10.25,14.25,-4.25,10.5,14.47,4.25))]:box('parapet_'+name,b,concrete)
 # Eight coherent enclosure volumes: upper glaze, opaque lower fronts/sides, slab and cap.
 for f in range(1,5):
  y=.55+2.7*f
  for x in (-6,6):
   q=f'balcony_{f}_{x}'
   box(q+'_slab',(x-1.15,y+.04,4.48,x+1.15,y+.18,5.35),concrete)
   box(q+'_cap',(x-1.15,y+2.55,4.48,x+1.15,y+2.65,5.35),concrete)
   box(q+'_panel_front',(x-1.11,y+.18,5.29,x+1.11,y+.85,5.34),panel)
   box(q+'_glass_front',(x-1.10,y+.85,5.29,x+1.10,y+2.55,5.32),glass)
   for s in (-1,1):
    a=x+s*1.1
    box(q+f'_panel_side_{s}',(a-.025,y+.18,4.5,a+.025,y+.85,5.32),panel)
    box(q+f'_glass_side_{s}',(a-.015,y+.85,4.5,a+.015,y+2.55,5.32),glass)
   for dx in (-1.1,-.55,0,.55,1.1):box(q+f'_mullion_{dx}',(x+dx-.025,y+.84,5.32,x+dx+.025,y+2.55,5.36),frame)
   box(q+'_rail',(x-1.13,y+.82,5.31,x+1.13,y+.88,5.36),frame)
 # Exact original corrected named assembly (not old whole wall); no replacements.
 selected=[35,45,46,48,49,50,51,52,53,54,55]+list(range(56,124))
 for mi in selected:node('entry_'+src[mi]['name'],mi,[-7.5,0,0])
 # Recover grouped source components with triangle spatial selection; exclude facade, include canopy supports.
 for mi in (2,3,16,29):
  for pi,prim in enumerate(src[mi]['primitives']):
   if mi==29 and pi==2:continue
   p=caps._array(doc,original,prim['attributes']['POSITION']);ix=caps._array(doc,original,prim['indices']).reshape(-1,3);t=p[ix]
   sel=((t[:,:,0]>=5.3)&(t[:,:,0]<=9.7)&(t[:,:,1]>=-0.001)&(t[:,:,1]<=3.15)&(t[:,:,2]>=4.0)&(t[:,:,2]<=6.2)).all(axis=1)
   if not sel.any():continue
   ii=ix[sel];unique,remap=np.unique(ii.reshape(-1),return_inverse=True);out=copy.deepcopy(prim)
   for k,ai in prim['attributes'].items():
    typ=doc['accessors'][ai]['type'];out['attributes'][k]=arr(caps._array(doc,original,ai)[unique],typ,34962)
   out['indices']=arr(remap,'SCALAR',34963);m=len(doc['meshes']);doc['meshes'].append({'name':f'entry_group_{mi}_{pi}','primitives':[out]});node(f'entry_group_{mi}_{pi}',m,[-7.5,0,0])
 doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();text+=b' '*(-len(text)%4);blob.extend(b'\0'*(-len(blob)%4));result=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob
 target.mkdir(parents=True);out=target/'symmetric_section02.glb';out.write_bytes(result)
 manifest={'sha256':hashlib.sha256(result).hexdigest(),'source':str(source),'source_sha256':claim['source_sha256'],'reference_not_texture':claim['reference'],'components':inv,'source_entry_mesh_indices':selected,'grouped_entry_selection':'triangles entirely in x[5.3,9.7],y[0,3.15],z[4.0,6.2], meshes 2,3,16,29 except wall primitive; complete canopy/flashing independently checked','source_windows':'meshes 124..133 and primitive 1 of meshes 36,37 translated','new_materials':['analytic_cream_balcony_panels','symmetric_mineral_facade neutral existing-mineral derivative; original normal/roughness reused with consistent UV0'], 'floor_count':5,'slot_centers':slots,'notes':'Nominal artistic dimensions; original binary data retained including unused resources; no interior; no aesthetic approval or engine import.'}
 (target/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8');print('GLB',out,'sha256',manifest['sha256'],'nodes',len(inv))
if __name__=='__main__':main()
