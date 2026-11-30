"""Window-scoped review of the versioned fiber study02; no rebuild/polling."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/harvested-fiber-tuft/refinement-03b/viewer'
MODEL=ROOT/'assets/environment_3d/harvested_fiber_tuft/revision_03/fibras_colhidas.glb'
s=importlib.util.spec_from_file_location('fiber02_existing_review',HERE.parent/'review.py')
base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
base.OUT=OUT;base.MODEL=MODEL;base.shared.OUT=OUT;base.shared.MODEL=MODEL

def prepare():
    page,runtime,model,meta=base.prepare()
    text=page.decode('utf8').replace('Fibras colhidas','Fibras colhidas — estudo 03')
    base.shared.atomic_write(OUT/'review.html',text.encode('utf8'))
    code=runtime.decode('utf8')
    replace=base.shared.replace_once
    code=replace(code,'renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));','renderer.setPixelRatio(2);')
    code=replace(code,'renderer.toneMappingExposure=1.12;','renderer.toneMappingExposure=1.0;')
    code=replace(code,'new THREE.HemisphereLight(0xffffff,0x78856e,2.0)','new THREE.HemisphereLight(0xffffff,0x78856e,.6)')
    code=replace(code,'new THREE.DirectionalLight(0xfff5df,3.2)','new THREE.DirectionalLight(0xfff5df,.95)')
    code=replace(code,'new THREE.DirectionalLight(0xdde9ff,1.2)','new THREE.DirectionalLight(0xdde9ff,.45)')
    code=replace(code,'targetY=height*.48;', '''targetY=height*.48;
     key.target.position.set(0,targetY,0);scene.add(key.target);
     key.position.set(-3*radius,targetY+5*radius,4*radius);
     const lightDistance=key.position.distanceTo(key.target.position);
     key.shadow.camera.left=-2.6*radius;key.shadow.camera.right=2.6*radius;
     key.shadow.camera.top=2.6*radius;key.shadow.camera.bottom=-2.6*radius;
     key.shadow.camera.near=Math.max(radius*.05,lightDistance-2.5*radius);
     key.shadow.camera.far=lightDistance+3*radius;
     key.shadow.bias=.00002;key.shadow.normalBias=radius*.0005;
     key.shadow.camera.updateProjectionMatrix();''')
    return text.encode('utf8'),code.encode('utf8'),model,meta

if __name__=='__main__':
    base.shared.lifecycle.OUT=OUT
    base.shared.lifecycle.prepare=prepare
    base.shared.lifecycle.atomic_write=base.shared.atomic_write
    try:base.shared.lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise
