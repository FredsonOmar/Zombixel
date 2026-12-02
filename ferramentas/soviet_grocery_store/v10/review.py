"""Same optical glass viewer, with both sides of the actual doorway accessible."""
from pathlib import Path
import importlib.util,traceback
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('v9_glass_review',ROOT/'ferramentas/soviet_grocery_store/v9/review.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
OUT=ROOT/'output/soviet-grocery-store/v10-pull-metal/review'
legacy.previous.base.OUT=OUT
legacy.previous.base.MODEL=ROOT/'output/soviet-grocery-store/v10-pull-metal/candidate/soviet_grocery_store_v10.glb'

def prepare():
 page,runtime,model,meta=legacy.prepare();page=page.decode('utf-8');text=runtime.decode('utf-8')
 anchor='<button data-view="top">Cobertura</button>'
 if page.count(anchor)!=1:raise ValueError('View button anchor drift')
 page=page.replace(anchor,anchor+'<button data-view="glass-outside">Entrada — fora</button><button data-view="glass-inside">Entrada — dentro</button>')
 anchor="if(view==='reverse')"
 replacement="""if(view==='glass-inside'||view==='glass-outside'){
      const pane=current.getObjectByName('V8_Entrance_lower_glazing_1');if(!pane)throw Error('Door pane missing');
      const box=new THREE.Box3().setFromObject(pane),c=box.getCenter(new THREE.Vector3());
      controls.minDistance=.1;controls.target.set(c.x,c.y-.23,c.z);
      if(view==='glass-inside'){
       // Existing exterior stair rail lies beyond the pane on this verified ray.
       controls.target.set(c.x+.335,2.30,c.z);
       camera.position.set(c.x+.335-2.8,3.88,c.z-2.0);
      }
      else camera.position.set(c.x-.8,c.y-.43,c.z+5.7);
     }
     else if(view==='reverse')"""
 if text.count(anchor)!=1:raise ValueError('View dispatch anchor drift')
 text=text.replace(anchor,replacement)
 return page.encode('utf-8'),text.encode('utf-8'),model,meta

if __name__=='__main__':
 legacy.previous.base.review.OUT=OUT;legacy.previous.base.review.prepare=prepare
 try:legacy.previous.base.review.main()
 except Exception:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
