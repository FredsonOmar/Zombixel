"""All-glass review: inherited entry controls plus front and side inside/outside."""
from pathlib import Path
import importlib.util,traceback
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('v10_review',ROOT/'ferramentas/soviet_grocery_store/v10/review.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
OUT=ROOT/'output/soviet-grocery-store/v11-all-glass/review'
legacy.legacy.previous.base.OUT=OUT
legacy.legacy.previous.base.MODEL=ROOT/'output/soviet-grocery-store/v11-all-glass/candidate/soviet_grocery_store_v11.glb'

def prepare():
 page,runtime,model,meta=legacy.prepare();page=page.decode('utf-8');text=runtime.decode('utf-8')
 anchor='<button data-view="glass-inside">Entrada — dentro</button>'
 if page.count(anchor)!=1:raise ValueError('Glass view button anchor drift')
 page=page.replace(anchor,anchor+'<button data-view="display-outside">Vitrines — fora</button><button data-view="display-inside">Vitrines — dentro</button><button data-view="side-outside">Lateral — fora</button><button data-view="side-inside">Lateral — dentro</button>')
 anchor="if(view==='glass-inside'||view==='glass-outside')"
 replacement="""if(['display-outside','display-inside','side-outside','side-inside'].includes(view)){
      const pane=current.getObjectByName('V8_Entrance_lower_glazing_1');if(!pane)throw Error('Reference entrance pane missing');
      const b=new THREE.Box3().setFromObject(pane);
      const offset=new THREE.Vector3(b.min.x+3.38,b.min.y-1.69,b.min.z-3.315);
      const target=view.startsWith('display')?new THREE.Vector3(2.74,2.40,3.415):new THREE.Vector3(-6.55,2.27,-1.11);
      const position=view==='display-outside'?new THREE.Vector3(2.74,2.60,15):view==='display-inside'?new THREE.Vector3(2.74,2.65,-2.9):view==='side-outside'?new THREE.Vector3(-11,2.7,0):new THREE.Vector3(-3.0,2.45,-1.11);
      controls.minDistance=.1;controls.target.copy(target.add(offset));camera.position.copy(position.add(offset));
     }
     else if(view==='glass-inside'||view==='glass-outside')"""
 if text.count(anchor)!=1:raise ValueError('Glass view dispatch drift')
 text=text.replace(anchor,replacement)
 anchor='function setView(view){'
 if text.count(anchor)!=1:raise ValueError('View FOV anchor drift')
 text=text.replace(anchor,"function setView(view){camera.fov=view==='display-inside'?50:34;camera.updateProjectionMatrix();")
 return page.encode('utf-8'),text.encode('utf-8'),model,meta

if __name__=='__main__':
 legacy.legacy.previous.base.review.OUT=OUT;legacy.legacy.previous.base.review.prepare=prepare
 try:legacy.legacy.previous.base.review.main()
 except Exception:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
