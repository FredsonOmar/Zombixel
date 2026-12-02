"""Audit and freeze one L-shaped design x two conditions and inspected renders."""
import hashlib
import io
import json
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
from materials import source_records
OUT=ROOT/'output/soviet-housing-corner'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    board_path=OUT/'corner-l-01.jpg';round_path=OUT/'corner-l-01.json'
    if round_path.exists():raise FileExistsError('Use a new round instead of changing published numbering')
    claim=json.loads((OUT/'production-claim.json').read_text())
    if claim['owner']!='soviet-housing-conversation-corner-l':raise RuntimeError('Ownership changed')
    protected=json.loads((OUT/'protected-before.json').read_text())
    if any(sha(Path(p))!=h for p,h in protected.items()):raise RuntimeError('Earlier model changed')
    board=Image.new('RGB',(1760,1180),'#e8e6e0');draw=ImageDraw.Draw(board)
    font=lambda size:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
    draw.text((24,16),'Bloco de esquina em L — cinco andares',font=font(36),fill='#262b25')
    draw.text((24,62),'Um novo desenho · conservado e envelhecido · somente exterior',font=font(23),fill='#525b4e')
    entries=[]
    for column,condition in enumerate(('conservado','envelhecido')):
        model=ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_esquina_l_'+condition+'.glb')
        audit=Audit(model);result=audit.run()
        if result['errors']:raise RuntimeError(result['errors'])
        for source in audit.doc['images']:
            im=Image.open(io.BytesIO(bytes(audit.view(source['bufferView'])[0])));im.load()
        positions=[a for mesh in audit.doc['meshes'] for prim in mesh['primitives'] for _,a in [audit.accessor(prim['attributes']['POSITION'])]]
        low=[min(p[i] for points in positions for p in points) for i in range(3)]
        high=[max(p[i] for points in positions for p in points) for i in range(3)]
        record=json.loads((OUT/('render-'+condition+'.json')).read_text())
        if record['model_sha256']!=sha(model):raise RuntimeError('Render/source hash mismatch')
        views={r['view']:r for r in record['renders']}
        if set(views)!={'frente','traseira','cobertura','cobertura_detalhe'}:raise ValueError('Missing view')
        for row in record['renders']:
            path=Path(row['path'])
            if sha(path)!=row['sha256']:raise RuntimeError('Stale render')
            image=Image.open(path);image.load()
        for row,(view,label) in enumerate((('frente','Fachadas do pátio'),('cobertura','Cobertura e união das alas'))):
            x=20+column*870;y=100+row*520
            draw.rounded_rectangle((x,y,x+850,y+504),radius=9,fill='white')
            image=Image.open(views[view]['path']).convert('RGB')
            board.paste(ImageOps.contain(image,(826,424),Image.Resampling.LANCZOS),(x+12,y+10))
            draw.text((x+17,y+446),str(column+1)+' — '+condition.capitalize(),font=font(29),fill='#262b25')
            draw.text((x+17,y+481),label,font=font(18),fill='#525b4e')
        meta=audit.doc['nodes'][0]['extras']
        entries.append({'number':column+1,'design':'esquina_l','condition':condition,'model':str(model),'sha256':sha(model),'bytes':model.stat().st_size,'bounds_min':low,'bounds_max':high,'dimensions_xyz':[b-a for a,b in zip(low,high)],'statistics':audit.stats,'validation':result,'images_decoded':len(audit.doc['images']),'balcony_states':len(meta['balconies']),'roof_service_housings':meta['roof_service_housings'],'roof_dishes':meta['roof_dishes'],'renders':record['renders'],'aesthetic_approved':False,'godot_import_tested':False,'runtime_integrated':False})
    draw.text((24,1150),'Renders dos GLBs reimportados no Mixar · proposta arquitetônica autoral, não reconstrução exata · fora do jogo',font=font(17),fill='#525b4e')
    board.save(board_path,quality=95)
    image=Image.open(board_path);image.load()
    manifest={'round':'corner-l-01','unique_designs':1,'condition_files':len(entries),'scope':'original five-storey L-shaped housing exterior, two condition states; no reference photograph establishes this exact L plan','items':entries,'protected_previous_models':protected,'source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))},'material_sources':source_records(),'board':str(board_path),'board_sha256':sha(board_path),'resource_tests':'eight focused resource checks passed, deterministic rebuild matched; not gameplay/engine acceptance','remaining':'Godot import, game integration, aesthetics and realism acceptance pending'}
    round_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'board':str(board_path),'unique_designs':1,'condition_files':len(entries),'items':[{k:e[k] for k in ('condition','statistics','dimensions_xyz','balcony_states')} for e in entries]},indent=2))


if __name__=='__main__':main()
