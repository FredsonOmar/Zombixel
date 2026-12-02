"""Bind the exact v7 model, preservation tests, comparisons and viewer evidence."""
from pathlib import Path
import hashlib,json,io
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v7-door-metal'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    model=BASE/'candidate/soviet_grocery_store_v7.glb';h=sha(model)
    meta=read(model.with_suffix('.asset.json'));pres=read(BASE/'preservation.json');repeat=read(BASE/'repeatability.json')
    render=read(BASE/'renders/render-manifest.json');before=read(BASE/'before/render-manifest.json');browser=read(BASE/'review/browser-validation.json');state=read(BASE/'review/review-session.json')
    assert meta['sha256']==pres['sha256']==render['sha256']==h
    assert pres['passed'] and pres['tests']==12 and pres['geometry_comparison_passed']
    assert repeat['candidate_sha256']==repeat['rebuild_sha256']==h and repeat['byte_identical']
    assert {r['mode'] for r in browser['results']}=={'close','crash'}
    assert all(r['sha256']==h and r['listener_closed'] and r['launcher_exit']==0 for r in browser['results'])
    assert browser['render_mesh_instances']==meta['render_mesh_instances']==13 and state['closed_at']
    assert before['sha256']==meta['baseline_sha256']
    b=next(i for i in before['images'] if i['image']=='entrance-metal-close.png')
    a=next(i for i in render['images'] if i['image']=='entrance-metal-close.png')
    for key in ('camera','target','lens','shift'):assert a[key]==b[key]
    image_files=[]
    for folder,manifest in [('before',before),('renders',render)]:
        for item in manifest['images']:
            p=BASE/folder/item['image'];assert sha(p)==item['image_sha256'];image_files.append(p)
    board=read(BASE/'boards/board-manifest.json');p=ROOT/board['board'];assert sha(p)==board['sha256'];image_files.append(p)
    for p in sorted((BASE/'review').glob('browser-*.png')):image_files.append(p)
    for p in image_files:
        with Image.open(p) as im:im.load()
    assert sha(ROOT/'output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb')==meta['baseline_sha256']
    assert sha(ROOT/'references/soviet-grocery-store/user-reference.png')=='a56e44d5d17f36480d45bd9fb062a3768fb8529b4f11252e2cc78c95de4c0416'
    source_files=[ROOT/'ferramentas/soviet_grocery_store/v3/render.py',ROOT/'ferramentas/soviet_grocery_store/v5/build.py',ROOT/'ferramentas/soviet_housing/validate.py']+sorted((ROOT/'ferramentas/soviet_grocery_store/v7').glob('*.*'))+[ROOT/'Revisar mercearia entrada v7.vbs']
    recipe=BASE/'recipe';recipe.mkdir(exist_ok=True)
    records=[]
    for source in source_files:
        rel=source.relative_to(ROOT);target=recipe/rel;payload=source.read_bytes()
        if target.exists():
            if target.read_bytes()!=payload:raise RuntimeError('Frozen recipe drift: '+str(rel))
        else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)
        records.append({'source':rel.as_posix(),'sha256':sha(source),'snapshot':target.relative_to(ROOT).as_posix()})
    receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'statistics':pres['statistics'],'focused_checks':12,'byte_identical_rebuild':True,'approved_sign_preserved':True,'viewer_orbit_zoom_close_crash_passed':True,'visual_review':'Inspected fixed-camera entrance A/B, contextual render and four browser views. Less uniform cool-grey lower paint, mild base grime; decorative grain remains an authored approximation. Door glazing is still flat/dark; notices and handle remain simplified. No global likeness approval.','human_visual_acceptance':'pending','integration':'not_authorized','regression':'Separate run; see general-regression.log; not a test of v7 Godot integration.','images':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in image_files],'sources':records,'first_browser_failure':'Preserved browser-first-attempt.log: observer expected 11 meshes but GLTFLoader splits 13 primitives; adapter now checks measured render instances, model unchanged.'}
    dest=BASE/'delivery-receipt.json'
    if dest.exists():raise FileExistsError(dest)
    dest.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'sha256':h,'checks':12,'images_decoded':len(image_files),'receipt':dest.relative_to(ROOT).as_posix()}))
if __name__=='__main__':main()
