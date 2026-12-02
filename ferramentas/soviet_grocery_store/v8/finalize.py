"""Bind current entrance model, exported tests, frozen recipe and real viewer QA."""
from pathlib import Path
import hashlib,json,socket,subprocess
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v8-entrance'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    destination=BASE/'delivery-receipt.json'
    if destination.exists():raise FileExistsError(destination)
    model=BASE/'candidate-c/soviet_grocery_store_v8.glb';h=sha(model)
    meta=read(model.with_suffix('.asset.json'));checks=read(BASE/'preservation-final.json');interfaces=read(BASE/'interface-checks-final.json')
    repeat=read(BASE/'repeatability-final.json');renders=read(BASE/'renders-final-c/render-manifest.json');browser=read(BASE/'review-c/browser-validation.json');state=read(BASE/'review-c/review-session.json');board=read(BASE/'boards-final-c/board-manifest.json')
    assert h==meta['sha256']==checks['sha256']==repeat['candidate_sha256']==repeat['rebuild_sha256']==renders['sha256']==state['sha256']
    assert checks['passed'] and checks['tests']==12 and checks['outside_entrance_exact']
    assert interfaces['passed'] and interfaces['count']==5 and interfaces['raw_sha256']==meta['raw_sha256']
    assert repeat['raw_byte_identical'] and repeat['merged_byte_identical']
    assert meta['raw_sha256']==repeat['raw_sha256']==repeat['raw_repeat_sha256']
    assert browser['orbit'] and browser['zoom'] and not browser['render_errors']
    assert {x['mode'] for x in browser['results']}=={'close','crash'}
    assert all(x['sha256']==h and x['viewer_loaded'] and x['listener_closed'] and x['launcher_exit']==0 for x in browser['results'])
    assert state['closed_at'];sock=socket.socket();sock.settimeout(1);assert sock.connect_ex(('127.0.0.1',state['port']))!=0;sock.close()
    p=subprocess.run(['C:/Windows/System32/tasklist.exe','/FI','PID eq '+str(state['browser_pid']),'/FO','CSV','/NH'],capture_output=True)
    assert p.returncode==0 and ('"'+str(state['browser_pid'])+'"').encode('ascii') not in p.stdout
    old=read(ROOT/'output/soviet-grocery-store/v7-door-metal/renders/render-manifest.json');oldclose=next(x for x in old['images'] if x['image']=='entrance-metal-close.png');newclose=next(x for x in renders['images'] if x['image']=='entrance-construction-close.png')
    for key in ('camera','target','lens','shift'):assert oldclose[key]==newclose[key]
    images=[]
    for item in renders['images']:
        path=BASE/'renders-final-c'/item['image'];assert sha(path)==item['image_sha256'];images.append(path)
    path=ROOT/board['board'];assert sha(path)==board['sha256'];images.append(path)
    for item in board['inputs']:assert sha(ROOT/item['image'])==item['sha256']
    images.extend(sorted((BASE/'review-c').glob('browser-*.png')))
    assert len(images)==7
    for image in images:
        with Image.open(image) as im:im.load()
    protected={'output/soviet-grocery-store/v7-door-metal/candidate/soviet_grocery_store_v7.glb':'6110605c807164e48223cc3d80132964fccfe354ddcbf3b803fa3be5b4fec63f','output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb':'3b8a168ae5217433b012f579e131f322450a9be37ace6c3cd41208462f78c9e7','assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb':'883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8','references/soviet-grocery-store/user-reference.png':'a56e44d5d17f36480d45bd9fb062a3768fb8529b4f11252e2cc78c95de4c0416'}
    for name,value in protected.items():assert sha(ROOT/name)==value
    producer=[HERE/'author_entrance.py',HERE/'author_entrance_b.py',HERE/'author_entrance_c.py',HERE/'build.py',HERE/'revision.json',ROOT/'ferramentas/soviet_housing/validate.py',ROOT/'output/soviet-grocery-store/v7-door-metal/candidate/maps/entrance-paint-base.png',ROOT/'output/soviet-grocery-store/v7-door-metal/candidate/maps/entrance-paint-roughness.png']
    recipe=BASE/'recipe-final';recipe.mkdir()
    records=[]
    for source in producer:
        rel=source.relative_to(ROOT);target=recipe/rel
        if source.suffix=='.png':records.append({'source':rel.as_posix(),'sha256':sha(source),'reuse_original':True});continue
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes());records.append({'source':rel.as_posix(),'sha256':sha(source),'snapshot':target.relative_to(ROOT).as_posix()})
    qa=[HERE/'verify.py',HERE/'check_joints.py',HERE/'render.py',HERE/'make_board.py',HERE/'review.py',HERE/'verify_browser.cjs',HERE/'repeat_author.py',ROOT/'ferramentas/soviet_grocery_store/v3/render.py',ROOT/'ferramentas/soviet_grocery_store/v5/review.py',ROOT/'ferramentas/soviet_grocery_store/review.py',ROOT/'ferramentas/soviet_grocery_store/v7/verify_browser.cjs',ROOT/'ferramentas/soviet_grocery_store/verify_browser.cjs',ROOT/'ferramentas/review_glock19.py',ROOT/'ferramentas/catalog_ui/viewer.js',ROOT/'ferramentas/catalog_ui/viewer.html',ROOT/'Revisar mercearia entrada v8.vbs']
    receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'statistics':checks['statistics'],'raw_sha256':meta['raw_sha256'],'focused_tests':12,'interface_checks':5,'raw_and_merged_rebuild_byte_identical':True,'old_faces_removed':checks['removed_triangles'],'new_faces_added':checks['added_triangles'],'unrelated_active_triangle_corners_exact':True,'approved_sign_preserved':True,'human_visual_acceptance':'pending','integration':'not_authorized','visual_assessment':'New separate central-leaf perimeter, shifted dividers/transom, pull on reference-supported left side, four left/two central/three right thin notices. Coplanar frame artifacts corrected. Glass encoded signal brighter, but remains an authored opaque approximation and notice content is nonsemantic; fine hinges/profile construction, paint wear and optical interior remain unlike photo. No whole-building fidelity claim.','inspected_images':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in images],'producer_dependencies':records,'qa_presentation_dependencies':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in qa],'protected_files':protected,'historical_attempts':'raw-a/candidate-a retained: dark glass and coplanar crossings. raw-b/candidate-b retained: notices too thick and floating. final-c notices thinned/seated. First final-c browser QA timed out waiting for CDP on second launch; closed owned processes were verified, full attempt archived under browser-attempt1-review-c, unchanged-model retry passed. Root cause unconfirmed.','regression':'No native integration performed; the prior general regression process/report is separate and cannot establish v8 Godot runtime or appearance.'}
    destination.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'sha256':h,'focused_tests':12,'interface_checks':5,'inspected_images':len(images),'viewer_closed':True,'receipt':destination.relative_to(ROOT).as_posix()}))
if __name__=='__main__':main()
