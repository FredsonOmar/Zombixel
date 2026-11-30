from pathlib import Path
from PIL import Image, ImageDraw
import json, struct, hashlib, math, shutil
ROOT=Path(__file__).resolve().parents[2]
BATCH=ROOT/'output/nature-props-02'; STAGE=BATCH/'staging'; REND=BATCH/'renders'
ENTRIES=[('nature_fallen_log','fallen_log.glb','fallen_log','Fallen log'),('nature_tree_stump','tree_stump.glb','tree_stump','Weathered stump'),('nature_mushroom_cluster','mushroom_cluster.glb','mushroom_cluster','Woodland mushrooms')]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def inspect(p):
    b=p.read_bytes(); assert b[:4]==b'glTF'; version,total=struct.unpack_from('<II',b,4); assert version==2 and total==len(b)
    n,typ=struct.unpack_from('<II',b,12); assert typ==0x4E4F534A
    doc=json.loads(b[20:20+n].decode().rstrip()); off=20+n; bn,bt=struct.unpack_from('<II',b,off); assert bt==0x004E4942 and off+8+bn==len(b); blob=b[off+8:off+8+bn]
    assert doc.get('meshes') and doc.get('nodes')
    component={5121:('B',1),5123:('<H',2),5125:('<I',4),5126:('<f',4)}
    for ac in doc.get('accessors',[]):
        if 'bufferView' not in ac: continue
        view=doc['bufferViews'][ac['bufferView']]; start=view.get('byteOffset',0)+ac.get('byteOffset',0); fmt,sz=component[ac['componentType']]; width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[ac['type']]; stride=view.get('byteStride',sz*width)
        assert start+view['byteLength']<=len(blob)
        if ac['componentType']==5126:
            for i in range(ac['count']):
                for k in range(width): assert math.isfinite(struct.unpack_from(fmt,blob,start+i*stride+k*sz)[0])
    triangles=0
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            pos=doc['accessors'][prim['attributes']['POSITION']]; ix=doc['accessors'][prim['indices']]; fmt,sz=component[ix['componentType']]; view=doc['bufferViews'][ix['bufferView']]; start=view.get('byteOffset',0)+ix.get('byteOffset',0)
            vals=[struct.unpack_from(fmt,blob,start+i*sz)[0] for i in range(ix['count'])]
            assert len(vals)%3==0 and max(vals)<pos['count']; triangles+=len(vals)//3
    return doc,triangles
records=[]
for aid,filename,stem,title in ENTRIES:
    src=STAGE/filename; doc,tris=inspect(src); dest_dir=ROOT/'assets/environment_3d'/aid; dest_dir.mkdir(parents=True,exist_ok=True); dest=dest_dir/filename
    if dest.exists():
        if sha(src)!=sha(dest): raise FileExistsError(f'Refusing to overwrite changed canonical asset {dest}')
    else:
        shutil.copy2(src,dest)
    assert sha(src)==sha(dest)
    image_path=REND/(stem+'.png'); im=Image.open(image_path); im.load(); assert im.size==(1000,800) and im.getbbox()
    rr=next(x for x in json.loads((BATCH/'render_manifest.json').read_text(encoding='utf-8'))['records'] if x['asset_id']==stem); assert sha(image_path)==rr['render_sha256'] and rr['model_sha256']==sha(src)
    records.append({'asset_id':aid,'model':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest),'bytes':dest.stat().st_size,'meshes':len(doc['meshes']),'materials':len(doc.get('materials',[])),'triangles':tris,'render':image_path.relative_to(ROOT).as_posix(),'render_sha256':sha(image_path),'status':'technical checks complete; human aesthetic acceptance and integration pending'})
    print(aid,'sha256='+sha(dest),'meshes='+str(len(doc['meshes'])),'triangles='+str(tris),'bytes='+str(dest.stat().st_size))
board=Image.new('RGB',(1536,600),(230,233,230)); draw=ImageDraw.Draw(board)
for i,(_,_,stem,title) in enumerate(ENTRIES):
    im=Image.open(REND/(stem+'.png')).convert('RGB'); im.thumbnail((480,510)); board.paste(im,(i*512+(512-im.width)//2,10)); draw.text((i*512+20,555),title.upper(),fill=(25,28,24))
sheet=BATCH/'nature-props-contact-sheet.png'; board.save(sheet); board.save(BATCH/'nature-props-final.png')
manifest={'batch':'nature-props-02','method':'Local procedural Mixar/bpy scripts; no external or paid generation.','items':records,'contact_sheet':{'path':sheet.relative_to(ROOT).as_posix(),'sha256':sha(sheet)},'known_issue':'Fresh Mixar builds were byte-compared; stump repeated exactly but fallen log and mushroom GLB BIN payloads varied (index/position bytes), while GLB JSON chunk stayed identical. Byte-for-byte deterministic export is not verified and remains a blocker.','pending':['byte-identical fresh-build gate unresolved for log and mushroom exports','Godot import/gameplay integration not run or authorized','human aesthetic acceptance pending','collision, LOD, and performance budgets not measured']}
(BATCH/'delivery_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('CONTACT_SHEET',sheet,'SHA256',sha(sheet))
