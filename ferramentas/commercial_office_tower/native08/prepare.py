"""Own a separate UV-inspection namespace; never rewrite published07 or GLB04."""
from pathlib import Path
import hashlib,json,struct,shutil,os,datetime
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/commercial-office-tower/revision-08';PROJECT=OUT/'godot-inspection'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if OUT.exists():raise FileExistsError(OUT)
    prior=ROOT/'output/commercial-office-tower/revision-07';pin=json.loads((prior/'viewer-pin.json').read_text(encoding='utf8'))
    for n,h in pin['source_files'].items():assert sha(prior/'godot-inspection'/n)==h
    claim=json.loads((HERE.parent/'ownership.json').read_text());assert claim['owner']=='commercial-tower-20261117-current'
    OUT.mkdir();(OUT/'ownership.json').write_text(json.dumps({'owner':'commercial-native08-20261117','parent_owner':claim['owner'],'scope':'Correct native texture UV routing only; retain selected glass07, no geometry/campaign/GLB edits','utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2),encoding='utf8')
    PROJECT.mkdir()
    for n in ['project.godot','inspection.tscn','facade_glass.gdshader','facade_glass.tres']:shutil.copy2(prior/'godot-inspection'/n,PROJECT/n)
    config=(PROJECT/'project.godot').read_text(encoding='utf8')
    config=config.replace('config/name="Edificio comercial - inspecao isolada 07"','config/name="Edificio comercial - revestimento UV 08"').replace('config/custom_user_dir="commercial-office-inspection07"','config/custom_user_dir="commercial-office-inspection08"')
    (PROJECT/'project.godot').write_text(config,encoding='utf8')
    shutil.copy2(prior/'godot-inspection/inspection.gd',PROJECT/'base.gd')
    shutil.copy2(HERE/'probe.gd',PROJECT/'inspection.gd');shutil.copy2(HERE/'coating.gdshader',PROJECT/'coating.gdshader')
    os.link(prior/'godot-inspection/model.glb',PROJECT/'model.glb')
    raw=(PROJECT/'model.glb').read_bytes();length=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+length]);b=raw[28+length:]
    def values(index):
        a=d['accessors'][index];v=d['bufferViews'][a['bufferView']];width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];size=np.dtype(dt).itemsize
        return np.ndarray((a['count'],width),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',width*size),size)).copy()
    expected={};roles=[]
    for i,m in enumerate(d['meshes']):
        for p in m['primitives']:
            material=d['materials'][p['material']]
            if material.get('extras',{}).get('origin_material') not in ['FacadePier','FacadeRidge','FacadeTrim']:continue
            at=p['attributes'];expected[m['name']]=np.concatenate([values(at['POSITION']),values(at['TEXCOORD_0']),values(at['TEXCOORD_1'])],axis=1).tolist();roles.append({'mesh':m['name'],'material':material['name'],'normal_texcoord':material['normalTexture']['texCoord'],'color_texcoord':material['pbrMetallicRoughness']['baseColorTexture']['texCoord']})
    assert len(expected)==9
    (PROJECT/'source-uv.json').write_text(json.dumps(expected,separators=(',',':')),encoding='utf8')
    protected={str(prior/'godot-inspection'/n):h for n,h in pin['source_files'].items()};extra=[ROOT/'project.godot',ROOT/'Abrir edificio comercial.vbs',ROOT/'Abrir edificio comercial no Godot.vbs',Path('C:/Projects/regression-automation/state/STOP')];protected.update({str(p):sha(p) for p in extra})
    (OUT/'contract.json').write_text(json.dumps({'owner':'commercial-native08-20261117','roles':roles,'protected':protected,'source_uv_sha256':sha(PROJECT/'source-uv.json'),'purpose':'UV mapping diagnostic before any correction; old native07 retained','positions_normals_tangents_indices_material_images_unchanged':True,'human_appearance_approved':False},ensure_ascii=False,indent=2),encoding='utf8');print(PROJECT)
if __name__=='__main__':main()
