"""Dedicated glass review: optical material, studio reflection only on six panes."""
from pathlib import Path
import importlib.util,traceback
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('grocery_v5_review',ROOT/'ferramentas/soviet_grocery_store/v5/review.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
OUT=ROOT/'output/soviet-grocery-store/v9-glass/review'
previous.base.OUT=OUT
previous.base.MODEL=ROOT/'output/soviet-grocery-store/v9-glass/candidate/soviet_grocery_store_v9.glb'

def prepare():
 page,runtime,model,meta=previous.prepare();text=runtime.decode('utf-8')
 anchor='const loader=new GLTFLoader();'
 env="""// Local neutral studio reflections only, not a recovered interior or photo.
 const envFaces=[];
 for(let face=0;face<6;face++){
  const canvas=document.createElement('canvas');canvas.width=128;canvas.height=128;
  const ctx=canvas.getContext('2d');const gradient=ctx.createLinearGradient(0,0,0,128);
  gradient.addColorStop(0,'#b8c9dc');gradient.addColorStop(.48,'#e7edf2');gradient.addColorStop(1,'#6d7474');ctx.fillStyle=gradient;ctx.fillRect(0,0,128,128);
  if(face!==3){ctx.fillStyle='#ffffff';ctx.fillRect(20,10,18,85);ctx.fillStyle='#c0c7c9';ctx.fillRect(80,20,30,76)}
  envFaces.push(canvas);
 }
 const cube=new THREE.CubeTexture(envFaces);cube.colorSpace=THREE.SRGBColorSpace;cube.needsUpdate=true;
 const pmrem=new THREE.PMREMGenerator(renderer);const glassStudio=pmrem.fromCubemap(cube).texture;cube.dispose();pmrem.dispose();
 """
 if text.count(anchor)!=1:raise ValueError('Loader anchor drift')
 text=text.replace(anchor,env+anchor)
 anchor='current.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true}});'
 replacement="""current.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true;
  for(const material of (Array.isArray(n.material)?n.material:[n.material])){
   if(material.name==='V9 Entrance clear optical glass'){
    if(!material.isMeshPhysicalMaterial||material.transmission<.999)throw Error('Glass transmission not imported');
    material.envMap=glassStudio;material.envMapIntensity=.75;material.needsUpdate=true;
    // Three's ordinary shadow-map pass does not transmit this thin glass.
    n.castShadow=false;
   }
  }
 }});"""
 if text.count(anchor)!=1:raise ValueError('Material traversal anchor drift')
 text=text.replace(anchor,replacement)
 anchor='window.__modelViewerTest={selectModel,setView,errors,renderer,controls,camera,scene,'
 if text.count(anchor)!=1:raise ValueError('Audit API anchor drift')
 text=text.replace(anchor,'window.__modelViewerTest={selectModel,setView,errors,renderer,controls,camera,scene,THREE,')
 return page,text.encode('utf-8'),model,meta

if __name__=='__main__':
 previous.base.review.OUT=OUT;previous.base.review.prepare=prepare
 try:previous.base.review.main()
 except Exception:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
