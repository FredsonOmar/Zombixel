"""Produce only the two new roof designs; preserve the existing flat-roof GLBs."""
import hashlib
import io
import json
from pathlib import Path
from PIL import Image
from build import build
from validate import Audit

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/soviet-housing-variations'
STYLES=('duas_aguas','quatro_aguas')
CONDITIONS=('conservado','envelhecido')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    base=[ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_'+condition+'.glb') for condition in CONDITIONS]
    protected={str(p):sha(p) for p in base}
    entries=[]
    for style in STYLES:
        for condition in CONDITIONS:
            path=build(condition=='envelhecido',style)
            audit=Audit(path);validation=audit.run()
            if validation['errors']:raise ValueError(validation['errors'])
            for image in audit.doc['images']:
                data=bytes(audit.view(image['bufferView'])[0])
                decoded=Image.open(io.BytesIO(data));decoded.load()
            positions=[audit.doc['accessors'][primitive['attributes']['POSITION']] for mesh in audit.doc['meshes'] for primitive in mesh['primitives']]
            low=[min(a['min'][i] for a in positions) for i in range(3)]
            high=[max(a['max'][i] for a in positions) for i in range(3)]
            entries.append({'id':style+'_'+condition,'roof_style':style,'condition':condition,'model':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'dimensions_xyz':[b-a for a,b in zip(low,high)],'statistics':audit.stats,'validation':validation,'roof_assembly':audit.doc['nodes'][0]['extras']['roof_reference_scope'],'aesthetic_approved':False,'gameplay_integrated':False,'godot_import_tested':False})
    if any(sha(Path(p))!=digest for p,digest in protected.items()):
        raise RuntimeError('A protected flat-roof model changed')
    expected={s+'_'+c for s in STYLES for c in CONDITIONS}
    if {entry['id'] for entry in entries}!=expected or len(entries)!=len(expected):
        raise RuntimeError('Incomplete or duplicate variation batch')
    OUT.mkdir(parents=True,exist_ok=True)
    ref=ROOT/'docs/main/references/soviet-buildings/user-roof-3.png'
    document={'scope':'two new pitched roof styles, each conserved/aged; same five-storey facade, original architectural variations, not exact real-building reconstruction','method':'local scripted geometry; existing project CC0 PBR sources; no external generation service','reference':{'path':str(ref),'sha256':sha(ref)},'protected_flat_models':protected,'items':entries}
    (OUT/'variations-manifest.json').write_text(json.dumps(document,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'new_models':len(entries),'protected_flat_models_unchanged':True,'ids':[entry['id'] for entry in entries]},indent=2))


if __name__=='__main__':main()
