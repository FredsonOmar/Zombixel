"""Create compact/long low-block studies without deforming facade modules.
No external generation, no game scene changes, no prior model overwrites.
"""
import hashlib
import argparse
import io
import json
from pathlib import Path
from PIL import Image
from build import build
from validate import Audit

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/soviet-housing-volumes'
DESIGNS=(('compacto',12,'Compacto · 12 módulos'),('alongado',24,'Alongado · 24 módulos'))
CONDITIONS=('conservado','envelhecido')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_protected(records):
    changed=[p for p,digest in records.items() if sha(Path(p))!=digest]
    if changed:raise RuntimeError('Protected models changed: '+str(changed))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resume',action='store_true');args=parser.parse_args()
    protected=json.loads((OUT/'protected-before.json').read_text(encoding='utf-8'))
    verify_protected(protected)
    entries=[]
    for design,count,label in DESIGNS:
        for condition in CONDITIONS:
            expected=ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_'+design+'_'+condition+'.glb')
            path=expected if args.resume and expected.exists() else build(condition=='envelhecido','flat',bay_count=count)
            audit=Audit(path);validation=audit.run()
            if validation['errors']:raise ValueError(validation['errors'])
            scope=audit.doc['nodes'][0].get('extras',{}).get('volume_variation',{})
            if scope.get('facade_bays')!=count or scope.get('floors')!=5:
                raise ValueError('Existing model does not match requested volume: '+str(path))
            for source in audit.doc['images']:
                image=Image.open(io.BytesIO(bytes(audit.view(source['bufferView'])[0])));image.load()
            positions=[audit.doc['accessors'][p['attributes']['POSITION']] for mesh in audit.doc['meshes'] for p in mesh['primitives']]
            low=[min(a['min'][i] for a in positions) for i in range(3)]
            high=[max(a['max'][i] for a in positions) for i in range(3)]
            entries.append({'id':design+'_'+condition,'design':design,'design_label':label,'condition':condition,'roof_style':'flat','facade_bays':count,'module_width':3,'body_width':count*3,'floors':5,'model':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'dimensions_xyz':[b-a for a,b in zip(low,high)],'statistics':audit.stats,'validation':validation,'aesthetic_approved':False,'gameplay_integrated':False,'godot_import_tested':False})
    verify_protected(protected)
    expected={s+'_'+c for s,_,_ in DESIGNS for c in CONDITIONS}
    if len(entries)!=4 or {e['id'] for e in entries}!=expected:raise ValueError('Incomplete or duplicate volume batch')
    refs=[ROOT/'docs/main/references/soviet-buildings/reference_1.jpg',ROOT/'docs/main/references/soviet-buildings/user-roof-1.png',ROOT/'docs/main/references/soviet-buildings/user-roof-2.png']
    manifest={'scope':'two low-block length studies, compact 12 bays and long 24 bays, each conserved/aged; same three-unit bay width and five floors, no exact real-building reconstruction','method':'local scripted geometry; no external credits or generation; existing verified project CC0 PBR maps','comparison_width':72.65,'protected_prior_models':protected,'references':[{'path':str(p),'sha256':sha(p)} for p in refs],'items':entries}
    (OUT/'variations-manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'new_models':len(entries),'protected_prior_models_unchanged':len(protected),'ids':[e['id'] for e in entries]},indent=2))


if __name__=='__main__':main()
