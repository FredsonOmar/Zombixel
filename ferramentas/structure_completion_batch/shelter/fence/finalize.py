import json,hashlib,struct
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4]; O=R/'output/structure-completion-batch/shelter/fence'; A=R/'assets/environment_3d/structure_completion_batch/shelter/fence'; states=['straight','corner','gate_closed','damaged']
expected=['3b0669f683e4bf10f5a55a381cfa9669a7b8dfd921901829daa3b35acc2bbdec','d02abf113e17a8abe97e1be3e9d6d88add242e8c2291e2200d37aa8c68909f25','1b7f115bfa25619b0a2db554eb1ab88a6fc5ef0b74ba4890611eae04d00b9829']
board=Image.new('RGB',(1000,1600),'white'); draw=ImageDraw.Draw(board); indexes=[]
for row,s in enumerate(states):
 render=json.loads((O/(s+'_render.json')).read_text()); audit=json.loads((O/(s+'_audit.json')).read_text()); support=json.loads((O/(s+'_supports.json')).read_text()); assert render['glb_sha256']==audit['sha256']==support['model_sha256']; assert [x['sha256'] for x in render['source_maps']]==expected
 raw=(R/render['glb']).read_bytes(); length=struct.unpack_from('<I',raw,12)[0]; gltf=json.loads(raw[20:20+length]); mats=gltf['materials']; timber=next(m for m in mats if m['name']=='Weathered timber'); assert 'baseColorTexture' in timber['pbrMetallicRoughness'] and 'metallicRoughnessTexture' in timber['pbrMetallicRoughness'] and 'normalTexture' in timber
 if s=='damaged':
  frag=next(o for o in support['objects_bounds_z_up'] if o['name'].startswith('fallen_fragment')); assert abs(frag['min'][2])<.001
 for col,img in enumerate(render['images']):
  file=R/img['file']; assert hashlib.sha256(file.read_bytes()).hexdigest()==img['sha256']; im=Image.open(file); im.load(); board.paste(im.resize((500,375)),(500*col,row*400+25)); draw.text((500*col+10,row*400+5),s+' '+img['view'],fill='black')
 record={'id':'rural_timber_fence','state':s,'glb':render['glb'],'sha256':render['glb_sha256'],'production':'original Mixar bpy script, not third-party mesh','render':render,'audit_report':str((O/(s+'_audit.json')).relative_to(R)),'supports_report':str((O/(s+'_supports.json')).relative_to(R)),'materials':'Poly Haven wood_planks diffuse, OpenGL normal and roughness embedded; recorded source hashes matched existing project provenance CC0-1.0','visual_inspection':'inspection light follows viewpoint; damaged rail ends are straight-cut, and fallen fragment is partially occluded from rear; simple clean timber, not splintered photoreal damage','aesthetic_approval':'pending','godot_import_and_gameplay':'not tested','limitations':['AABB rail contacts are broad-phase, not exact intersection or structural validation','UV overlap/texel density and lightmap UV not assessed','No collision or LOD assets','No animation or gate sweep tested']}
 (A/('rural_timber_fence_'+s+'.json')).write_text(json.dumps(record,indent=2),encoding='utf-8'); indexes.append({'state':s,'glb_sha256':render['glb_sha256'],'images':render['images']})
board.save(O/'inspection_board.png'); boardhash=hashlib.sha256((O/'inspection_board.png').read_bytes()).hexdigest(); (O/'board.json').write_text(json.dumps({'board_sha256':boardhash,'states':indexes},indent=2),encoding='utf-8'); print('board',boardhash,'records',len(indexes))
