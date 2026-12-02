"""Record hashes, raster decode and model bounds for inspection evidence."""
from pathlib import Path
from PIL import Image
import hashlib, json, struct, io
from materials import source_records
R=Path(__file__).resolve().parents[2]; out=R/'output/soviet-housing-low'; models=R/'assets/environment_3d/soviet_housing'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
result={
    'revision':'flat-roof-service-structures',
    'reference':{'path':str(R/'docs/main/references/soviet-buildings/reference_1.jpg'),'sha256':sha(R/'docs/main/references/soviet-buildings/reference_1.jpg'),'source':'https://commons.wikimedia.org/wiki/File:Panel_Khrushchev_house_in_Tomsk.jpg'},
    'method':'original scripted geometry; existing verified project Poly Haven CC0 maps, locally tinted/high-pass mineral albedo, raised roughness floor and original runoff masks; exported GLBs reimported in Mixar Cycles',
    'correction_scope':'this report covers only the existing two flat-roof condition variants; pitched roofs are a separate batch in output/soviet-housing-variations/variations-manifest.json; flat roof reference scope and historical render evidence are preserved',
    'dimension_scope':'author-proposed model units, not surveyed dimensions of the building',
    'render_review':'twelve current GLB renders decoded and visually inspected, including elevated roof overview and detail for both variants; access housings, vents, parapet, membrane laps, supported conduits and curved satellite dishes visible; layout/dimensions are artistic approximations, aesthetic and realism acceptance pending',
    'user_roof_references':[{'path':str(R/'docs/main/references/soviet-buildings'/('user-roof-'+str(i)+'.png')),'sha256':sha(R/'docs/main/references/soviet-buildings'/('user-roof-'+str(i)+'.png')),'scope':'flat roof detail reference' if i<3 else 'pitched roof lead used in the separate variations batch, not in these flat-roof models','rights':'user supplied reference; source/reuse terms unverified; image pixels not embedded in model'} for i in (1,2,3)],
    'render_execution_note':'Combined render command was interrupted by the tool timeout after eight completed captures; four remaining aged views were rendered successfully in a scoped resume. roof-final-render.log and roof-render-resume.log are the execution evidence; render-manifest.json covers only the resumed subset.',
    'engine_import_tested':False,'runtime_integrated':False,'aesthetic_approved':False,
    'material_sources':source_records(),
    'source_hashes':{p.name:sha(p) for p in sorted((R/'ferramentas/soviet_housing').glob('*.py'))},'files':[]
}
for p in [models/('bloco_baixo_'+condition+'.glb') for condition in ('conservado','envelhecido')]:
    raw=p.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]; d=json.loads(raw[20:20+n]); base=20+n+8
    images=[]
    for im in d['images']:
        v=d['bufferViews'][im['bufferView']]; img=Image.open(io.BytesIO(raw[base+v.get('byteOffset',0):base+v.get('byteOffset',0)+v['byteLength']]));img.load();images.append({'size':img.size,'mode':img.mode})
    positions=[d['accessors'][primitive['attributes']['POSITION']] for mesh in d['meshes'] for primitive in mesh['primitives']]
    minimum=[min(a['min'][i] for a in positions) for i in range(3)]
    maximum=[max(a['max'][i] for a in positions) for i in range(3)]
    result['files'].append({'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'embedded_images_decoded':images,'bounds_min':minimum,'bounds_max':maximum,'dimensions_xyz':[b-a for a,b in zip(minimum,maximum)],'roof_assembly':d['nodes'][0].get('extras',{}).get('roof_reference_scope')})
for p in sorted(out.glob('*.png')):
    im=Image.open(p);im.load();result['files'].append({'path':str(p),'sha256':sha(p),'size':im.size,'mode':im.mode})
(out/'provenance.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False,indent=2))
