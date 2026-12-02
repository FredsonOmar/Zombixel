"""Same all-glass viewer, now with uniform existing white internal shell."""
from pathlib import Path
import importlib.util,traceback,os
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('v11_review',ROOT/'ferramentas/soviet_grocery_store/v11/review.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
OUT=Path(os.environ.get('GROCERY_V12_REVIEW_OUT',str(ROOT/'output/soviet-grocery-store/v12-white-interior/review-a'))).resolve()
OUT.relative_to(ROOT/'output/soviet-grocery-store/v12-white-interior')
base=previous.legacy.legacy.previous.base
base.OUT=OUT
base.MODEL=Path(os.environ.get('GROCERY_V12_REVIEW_MODEL',str(ROOT/'output/soviet-grocery-store/v12-white-interior/candidate-a/soviet_grocery_store_v12.glb'))).resolve()
base.MODEL.relative_to(ROOT/'output/soviet-grocery-store')

def prepare():
 page,runtime,model,meta=previous.prepare();page=page.decode('utf-8');text=runtime.decode('utf-8')
 anchor='<button data-view="side-inside">Lateral — dentro</button>'
 if page.count(anchor)!=1:raise ValueError('Inside controls anchor drift')
 page=page.replace(anchor,anchor+'<button data-view="interior-room">Interior — conjunto</button><button data-view="interior-back">Interior — fundo</button>')
 anchor="if(['display-outside','display-inside','side-outside','side-inside'].includes(view))"
 replacement="""if(view==='interior-room'||view==='interior-back'){
      const pane=current.getObjectByName('V8_Entrance_lower_glazing_1');const b=new THREE.Box3().setFromObject(pane),offset=new THREE.Vector3(b.min.x+3.38,b.min.y-1.69,b.min.z-3.315);
      camera.fov=62;camera.updateProjectionMatrix();controls.minDistance=.1;
      const target=view==='interior-room'?new THREE.Vector3(-1.2,2.1,1.0):new THREE.Vector3(0,2.0,-3.21);
      const position=view==='interior-room'?new THREE.Vector3(5.1,2.15,-2.6):new THREE.Vector3(-3.0,2.2,2.2);
      controls.target.copy(target.add(offset));camera.position.copy(position.add(offset));
     }
     else if(['display-outside','display-inside','side-outside','side-inside'].includes(view))"""
 if text.count(anchor)!=1:raise ValueError('Interior dispatch anchor drift')
 text=text.replace(anchor,replacement)
 anchor='function setView(view){'
 if text.count(anchor)!=1:raise ValueError('Interior-light view anchor drift')
 # Keep the original exterior presentation. Neutral inside-only ground bounce
 # avoids presenting the same white roof texture as olive green in this viewer.
 text=text.replace(anchor,"function setView(view){const insideView=view.endsWith('-inside')||view.startsWith('interior-');for(const light of scene.children){if(light.isHemisphereLight)light.groundColor.set(insideView?0xcccccc:0x78856e);}")
 return page.encode('utf-8'),text.encode('utf-8'),model,meta

if __name__=='__main__':
 base.review.OUT=OUT;base.review.prepare=prepare
 try:base.review.main()
 except Exception:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
