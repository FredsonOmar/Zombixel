"""Final support group reconciliation; no generation or implicit aesthetic approval."""
from pathlib import Path
import hashlib,json,sys,textwrap
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/structure-completion-batch/support'
sys.path[:0]=[str(ROOT/'ferramentas/fuel_station'),str(Path(__file__).resolve().parent.parent)]
from validate import Audit
from tangent_check import audit_tangent_basis

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    scope=json.loads((ROOT/'ferramentas/structure_completion_batch/manifest.json').read_text(encoding='utf-8'))
    repeat=json.loads((OUT/'determinism.json').read_text(encoding='utf-8'))
    geometry=json.loads((OUT/'geometry-checks.json').read_text(encoding='utf-8'))
    assert repeat['passed'] and repeat['artifacts']==13 and geometry['passed']
    frames={}
    for p in sorted(OUT.glob('final_*/manifest.json'),key=lambda p:p.stat().st_mtime):
        report=json.loads(p.read_text(encoding='utf-8'))
        if report['status']=='complete':
            for row in report['frames']: frames[(Path(row['glb']).name,row['glb_sha256'])]=row
    artifacts=[]
    canvas=Image.new('RGB',(1600,2000),'#eceeeb');draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
    states={'intact':'íntegro','closed':'fechado','open':'aberto','present':'com extintor','empty_bracket':'suporte vazio','open_empty':'aberto vazio','stack_a':'arranjo A','stack_b':'arranjo B','stack_c':'arranjo C'}
    for item in scope['items']:
        if item['group']!='support':continue
        for state in item['states']:
            name=item['id']+'_'+state;p=ROOT/'assets/environment_3d/structure_completion_batch/support'/(name+'.glb');digest=sha(p)
            assert all(r['hashes'][name]==digest for r in repeat['rounds'])
            a=Audit(p);audit=a.run();basis=audit_tangent_basis(a)
            assert not audit['errors'] and not audit['warnings'] and basis['passed'],name
            frame=frames[(p.name,digest)];image=Path(frame['frame']);assert sha(image)==frame['frame_sha256']
            with Image.open(image) as im:
                im.load();size=list(im.size);thumb=im.convert('RGB');thumb.thumbnail((388,400))
            index=len(artifacts);x=index%4*400;y=index//4*500
            canvas.paste(thumb,(x+(400-thumb.width)//2,y))
            caption=item['label']+' · '+states[state]
            draw.multiline_text((x+10,y+410),'\n'.join(textwrap.wrap(caption,width=30)),fill='#172920',font=font,spacing=4)
            validation={'audit':audit,'tangent_basis':basis,'deterministic_two_fresh_builds':True,'targeted_geometry_checks':[r for r in geometry['checks'] if r['asset']==name],'visual_review':'final render inspected; human approval pending','material_policy':'Existing wood maps for bench; subdued normal/roughness proxies for rubber, vinyl, case, painted bench metal. Clean enamel, cabinetry, extinguisher and cartons use analytical PBR scalars, not claimed scanned materials.'}
            artifacts.append({'id':item['id'],'state':state,'glb':str(p),'sha256':digest,'meshes':audit['statistics']['meshes'],'triangles':audit['statistics']['triangles'],'renders':[{'path':str(image),'sha256':frame['frame_sha256'],'model_sha256':digest,'dimensions':size}],'validation':validation})
    assert len(artifacts)==13
    board=OUT/'support-final-board.png';canvas.save(board)
    result={'status':'technically_verified','artifacts':artifacts,'board':{'path':str(board),'sha256':sha(board)},'evidence':['determinism.json','geometry-checks.json'],'limitations':['Human aesthetic approval pending','No Godot import/gameplay/collisions/LOD integration claimed','Targeted geometry samples are not exhaustive collision or engineering certification','Analytical untextured PBR used where appropriate; proxies are not source material scans']}
    (OUT/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'designs':len({r['id'] for r in artifacts}),'files':len(artifacts),'geometry_checks':len(geometry['checks']),'board':str(board)},ensure_ascii=False))

if __name__=='__main__':main()
