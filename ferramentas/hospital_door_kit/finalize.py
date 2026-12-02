"""Publish metadata and delivery board only after checking final evidence hashes."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
ASSETS=ROOT/'assets/environment_3d/hospital_door_kit'
OUT=ROOT/'output/hospital-door-kit'
LABELS={'room_closed':'Sala — fechada','room_open':'Sala — aberta','room_damaged':'Sala — amassada',
        'double_closed':'Dupla — fechada','double_open':'Dupla — aberta',
        'fire_closed':'Corta-fogo — fechada','fire_open':'Corta-fogo — aberta'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    validation=json.loads((ASSETS/'validation.json').read_text(encoding='utf8'))
    geometry=json.loads((ASSETS/'geometry-validation.json').read_text(encoding='utf8'))
    reimport=json.loads((ASSETS/'reimport_validation.json').read_text(encoding='utf8'))
    renders=json.loads((OUT/'renders/render-manifest.json').read_text(encoding='utf8'))
    browser=json.loads((OUT/'viewer/browser-validation.json').read_text(encoding='utf8'))
    by_id={r['id']:r for r in validation['models']}
    assert set(by_id)==set(LABELS) and len(by_id)==7 and geometry['status']=='PASS'
    for row in geometry['models']:assert row['sha256']==by_id[row['id']]['sha256']
    for r in renders['records']:
        assert r['glb_sha256']==by_id[r['id']]['sha256']
        path=ROOT/r['image'];assert sha(path)==r['image_sha256']
        im=Image.open(path);im.load()
    assert browser['models']==list(LABELS) and browser['orbit'] and browser['zoom'] and browser['complete_model_framing'] and browser['render_errors']==[]
    for result in browser['results']:
        assert result['listener_closed'] and result['browser_closed'] and result['supervisor_closed']
        for slug,h in result['sha256'].items():assert h==by_id[slug]['sha256']
    metadata=[]
    for slug,label in LABELS.items():
        path=ASSETS/(slug+'.glb');row=by_id[slug];assert sha(path)==row['sha256']==reimport[slug]['sha256']
        xyz=reimport[slug]['bounds_mixar_xyz_m']
        item={**row,'label':label,'file':path.name,'design':slug.split('_')[0],'state':slug.split('_')[1],
              'dimensions_y_up_m':[xyz[0][1]-xyz[0][0],xyz[2][1]-xyz[2][0],xyz[1][1]-xyz[1][0]],
              'pivots_mixar_z_up':reimport[slug]['pivot_nodes'],'method':'Original local script geometry, Mixar/bpy; no external generation',
              'materials':'Calibrated plaster albedo and restrained OpenGL normal map reused as painted-sheet study; scalar roughness. Not measured commercial door material.',
              'scope':'Static visual state; artistic dimensions, no fire rating or accessibility certification; no collision, animation, Godot integration or human aesthetic approval'}
        path.with_suffix('.asset.json').write_text(json.dumps(item,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        metadata.append(item)
    provenance={'unique_designs':3,'static_states':7,'models':metadata,'source_textures':validation['source_textures'],
                'method':'Script-authored local geometry; Mixar reimport/render; no model generation service',
                'source':'ferramentas/hospital_door_kit/build.py','source_sha256':sha(ROOT/'ferramentas/hospital_door_kit/build.py'),
                'limits':geometry['limits']+['Door glazing is a simplified tinted opaque glass-like material, not physically transmissive glass.']}
    (ASSETS/'PROVENANCE.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    tiles=[('room_closed','front','1 — Sala fechada'),('room_open','front','1 — Sala aberta'),('room_damaged','front','1 — Sala amassada'),
           ('double_closed','front','2 — Dupla fechada'),('double_open','front','2 — Dupla aberta'),('room_damaged','detail','Detalhe — amassado na chapa'),
           ('fire_closed','front','3 — Corta-fogo fechada'),('fire_open','front','3 — Corta-fogo aberta'),('fire_closed','detail','Detalhe — barra de empurrar')]
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
    board=Image.new('RGB',(1380,1500),'#303030');draw=ImageDraw.Draw(board)
    for i,(slug,view,title) in enumerate(tiles):
        image=Image.open(OUT/'renders'/(slug+'_'+view+'.png'));image.load();image=image.convert('RGB');image.thumbnail((444,444),Image.Resampling.LANCZOS)
        x=(i%3)*460;y=(i//3)*500
        draw.text((x+12,y+15),title,font=font,fill='white')
        board.paste(image,(x+(460-image.width)//2,y+52))
    board.save(OUT/'renders/quadro-portas.png')
    report={'status':'PASS','designs':3,'states':7,'total_triangles':sum(r['triangles'] for r in by_id.values()),'render_images':len(renders['records']),
            'board':(OUT/'renders/quadro-portas.png').relative_to(ROOT).as_posix(),'board_sha256':sha(OUT/'renders/quadro-portas.png'),
            'evidence_hashes':{'geometry':sha(ASSETS/'geometry-validation.json'),'browser':sha(OUT/'viewer/browser-validation.json'),'renders':sha(OUT/'renders/render-manifest.json')},
            'pending':['Godot/import/runtime and central regression: central execution lock occupied','Collision, LOD, animation and gameplay integration','Human aesthetic approval; principal catalog republication']}
    (OUT/'final-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
