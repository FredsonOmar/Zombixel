"""Create verified local production report for asymmetric L."""
import hashlib, io, json, sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-corner-asymmetric'
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    claim=json.loads((OUT/'production-claim.json').read_text(encoding='utf8'))
    assert claim['owner']=='soviet-housing-conversation-corner-asymmetric'
    report={'asset':'bloco baixo L assimétrico 42x18', 'method':'autoria local procedural', 'plan':[[0,0],[42,0],[42,9],[9,9],[9,18],[0,18]], 'floor_count':5,'module':3,'arm_depth':9,'conditions':{},'tests':'test-asymmetric-independent.log e test-*-previous.log', 'determinism':'determinism-independent.log; hashes idênticos em processo separado', 'review':'Renders Mixar reimportados; fachada legível; envelhecimento pouco distinto em escala geral. Aprovação estética pendente.', 'pending':['aprovação estética','importação Godot','integração runtime','regressão geral (bloqueio de runners e STOP)'], 'limitations':['raios são amostras finitas, não certificação de colisão','auditoria offline não é Khronos Validator'], 'protected_count':0}
    for name,digest in json.loads((OUT/'protected-before.json').read_text()).items():
        assert sha(Path(name))==digest; report['protected_count']+=1
    for condition in ('conservado','envelhecido'):
        man=json.loads((OUT/f'render-{condition}.json').read_text()); model=Path(man['model']); assert sha(model)==man['model_sha256']
        audit=Audit(model); result=audit.run(); assert not result['errors'] and result['statistics']['degenerate_triangles']==0
        assert len(man['renders'])==4
        for r in man['renders']:
            p=Path(r['path']); assert sha(p)==r['sha256']
            with Image.open(p) as im: im.load()
            if r['view']!='cobertura_detalhe': assert r['whole_model_in_frame']
        doc=audit.doc; blob=audit.buffers[0]
        images=[]
        for img in doc['images']:
            bv=doc['bufferViews'][img['bufferView']]; data=blob[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
            with Image.open(io.BytesIO(data)) as im: im.load(); images.append({'size':list(im.size),'mode':im.mode})
        mins=[float('inf')]*3; maxs=[float('-inf')]*3
        for mesh in doc['meshes']:
            for prim in mesh['primitives']:
                for p in audit.accessor(prim['attributes']['POSITION'])[1]:
                    for i in range(3): mins[i]=min(mins[i],p[i]); maxs[i]=max(maxs[i],p[i])
        report['conditions'][condition]={'model':str(model),'sha256':sha(model),'stats':result['statistics'],'bounds_xyz':[mins,maxs],'decoded_images':images,'renders':man['renders']}
    assert report['protected_count']==12
    a=report['conditions']['conservado']['renders']; b=report['conditions']['envelhecido']['renders']
    assert [(x['view'],x['camera_xyz'],x['target_xyz']) for x in a]==[(x['view'],x['camera_xyz'],x['target_xyz']) for x in b]
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'conditions':{k:{'sha256':v['sha256'],'statistics':v['stats'],'bounds':v['bounds_xyz'],'decoded':len(v['decoded_images'])} for k,v in report['conditions'].items()},'protected':report['protected_count']},indent=2))
if __name__=='__main__': main()
