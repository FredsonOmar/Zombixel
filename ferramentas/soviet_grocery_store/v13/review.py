"""Existing viewer, unchanged inside light, exterior finish detail cameras."""
from pathlib import Path
import importlib.util,os,traceback
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('v12_review',ROOT/'ferramentas/soviet_grocery_store/v12/review.py');previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
OUT=Path(os.environ.get('GROCERY_V13_REVIEW_OUT',str(ROOT/'output/soviet-grocery-store/v13-exterior-finish/review-b'))).resolve();OUT.relative_to(ROOT/'output/soviet-grocery-store/v13-exterior-finish')
base=previous.base;base.OUT=OUT
base.MODEL=Path(os.environ.get('GROCERY_V13_REVIEW_MODEL',str(ROOT/'output/soviet-grocery-store/v13-exterior-finish/candidate-b/soviet_grocery_store_v13.glb'))).resolve();base.MODEL.relative_to(ROOT/'output/soviet-grocery-store')

def prepare():
 page,runtime,model,meta=previous.prepare();page=page.decode('utf-8');text=runtime.decode('utf-8')
 anchor='<button data-view="interior-back">Interior — fundo</button>'
 if page.count(anchor)!=1:raise ValueError('Finish controls anchor drift')
 page=page.replace(anchor,anchor+'<button data-view="finish-front">Acabamento — frente</button><button data-view="finish-base">Acabamento — base</button>')
 anchor="if(view==='interior-room'||view==='interior-back')"
 replacement="""if(view==='finish-front'||view==='finish-base'){
      const pane=current.getObjectByName('V8_Entrance_lower_glazing_1'),b=new THREE.Box3().setFromObject(pane),offset=new THREE.Vector3(b.min.x+3.38,b.min.y-1.69,b.min.z-3.315);
      camera.fov=view==='finish-base'?42:38;camera.updateProjectionMatrix();controls.minDistance=.1;
      const target=view==='finish-base'?new THREE.Vector3(-3.7,1.4,3.5):new THREE.Vector3(0,2.3,3.4);
      const position=view==='finish-base'?new THREE.Vector3(-5.1,1.5,9.3):new THREE.Vector3(0,2.4,23);
      controls.target.copy(target.add(offset));camera.position.copy(position.add(offset));
     }
     else if(view==='interior-room'||view==='interior-back')"""
 if text.count(anchor)!=1:raise ValueError('Finish camera anchor drift')
 text=text.replace(anchor,replacement)
 return page.encode('utf-8'),text.encode('utf-8'),model,meta
if __name__=='__main__':
 base.review.OUT=OUT;base.review.prepare=prepare
 try:base.review.main()
 except Exception:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
