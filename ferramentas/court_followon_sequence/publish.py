"""Publish a frozen inspected candidate after hash-bound gates."""
from pathlib import Path
import json,sys,os
from PIL import Image,ImageDraw,ImageFont
from geometry import collect,sha,ROOT
from build_checked import claim_for


def main():
    asset,run1,run2=sys.argv[1:];claim=claim_for(asset);out=ROOT/claim['output_namespace'];tools=ROOT/claim['source_namespace'];filename=Path(claim['filename']);name=filename.stem+'_corrected.glb';a=out/run1/name;b=out/run2/name;h=sha(a);assert sha(b)==h
    for run in (run1,run2):
        recipe=json.loads((out/run/'recipe.json').read_text());assert recipe['sha256']==h and recipe['builder_sha256']==sha(ferramentas/'build.py') and recipe['pipeline_sha256']==sha(Path(__file__).parent/'build_checked.py') and recipe['correction_dependency_sha256']==sha(ROOT/'ferramentas/roadside_return_point/tangent_correction.py')
    geometry=json.loads((out/'geometry-final.json').read_text());assert geometry['sha256']==h and geometry['passed'] and all(geometry['checks'].values()) and all(geometry['negative_controls_detected'].values())
    renders=out/'final-renders';render=json.loads((renders/'render-manifest.json').read_text());assert render['model_sha256']==h and render['script_sha256']==sha(Path(__file__).parent/'render.py');assert len(render['images'])==4 and {r['view'] for r in render['images']}=={'overview','opposite','elevated','detail'}
    labels={'overview':'Visão geral','opposite':'Lado oposto','elevated':'Vista elevada','detail':'Detalhe da geometria'}
    board=Image.new('RGB',(1400,1160),'white');draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
    for i,row in enumerate(render['images']):
        p=Path(row['path']);assert sha(p)==row['sha256'];image=Image.open(p);image.load();image=image.convert('RGB');image.thumbnail((700,535));x=(i%2)*700;y=(i//2)*580;board.paste(image,(x,y+40));draw.text((x+12,y+6),labels[row['view']],font=font,fill='black')
    board.save(renders/'prancha.png')
    objects,audit=collect(a);allpoints=__import__('numpy').concatenate(list(objects.values())).reshape(-1,3);extent=(allpoints.max(axis=0)-allpoints.min(axis=0)).tolist()
    metadata={'asset_id':asset,'label':claim['label'],'sha256':h,'meshes':len(objects),'triangles':sum(len(t) for t in objects.values()),'dimensions_y_up_m':extent,'embedded_images':len(audit['images']),'method':'Original locally scripted Mixar/bpy geometry; analytical PBR basecolor/roughness/metalness, no source texture images or external generation','sources':[],'builder_sha256':sha(ferramentas/'build.py'),'scope':claim['scope'],'aesthetic_approval':'pending','engine_integration':'pending; central STOP preserved','limitations':['Static artistic environment, not engineered/certified equipment','Analytical uniform materials, faceted tubes/curves; not approved photorealism','No collision, LOD, animation, operating systems or gameplay integration'],'geometry_report':(out/'geometry-final.json').relative_to(ROOT).as_posix(),'render_manifest':(renders/'render-manifest.json').relative_to(ROOT).as_posix()}
    target=ROOT/claim['asset_namespace']/filename;claim_for(asset)
    if target.exists():assert sha(target)==h,'Refuse replacing different published revision'
    else:
        target.parent.mkdir(parents=True,exist_ok=True);temporary=target.with_suffix('.candidate.glb');temporary.write_bytes(a.read_bytes());assert sha(temporary)==h;os.replace(temporary,target)
    meta=target.with_suffix('.asset.json');temporary=meta.with_suffix('.candidate.json');temporary.write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf8');os.replace(temporary,meta)
    assert sha(target)==json.loads(meta.read_text(encoding='utf8'))['sha256']
    record={'asset_id':asset,'owner':claim['owner'],'status':'published_browser_acceptance_pending','model':target.relative_to(ROOT).as_posix(),'sha256':h,'run_pair':[run1,run2],'source_sha256':sha(ferramentas/'build.py'),'geometry_script_sha256':sha(ferramentas/'test_geometry.py'),'geometry_observer_sha256':sha(Path(__file__).parent/'geometry.py'),'metadata':metadata,'pending':['real launcher/browser verification','human aesthetics','Godot, collision, LOD, gameplay integration']}
    (ferramentas/'production.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(metadata,ensure_ascii=False))


if __name__=='__main__':main()
