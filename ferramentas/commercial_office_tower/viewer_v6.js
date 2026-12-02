(async()=>{
'use strict';
const errors=[];window.addEventListener('error',e=>errors.push(String(e.message)));window.addEventListener('unhandledrejection',e=>errors.push(String(e.reason)));
try{
 const {THREE,OrbitControls,GLTFLoader}=await import('/ui/vendor.js');
 const data=JSON.parse(document.querySelector('#viewer-models').textContent);
 const floorCount=data.model.floor_count,roofY=data.model.roof_elevation;
 const scene=new THREE.Scene();scene.background=new THREE.Color('#dbe7ed');
 const camera=new THREE.PerspectiveCamera(42,innerWidth/innerHeight,.035,1500);
 const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.setSize(innerWidth,innerHeight);
 renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.85;
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
 const canvas=renderer.domElement;canvas.tabIndex=0;document.querySelector('#viewer').appendChild(canvas);
 scene.add(new THREE.HemisphereLight(0xeaf6ff,0x888677,.95));
 const sun=new THREE.DirectionalLight(0xfff3df,2.3);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.00012;sun.shadow.normalBias=.035;sun.shadow.camera.near=.2;sun.shadow.camera.far=300;scene.add(sun,sun.target);
 const fill=new THREE.DirectionalLight(0xc4e0f1,.65);fill.position.set(-30,50,-50);scene.add(fill);
 // Studio sky used only for reflections, not copied into the asset or its glass.
 const sky=document.createElement('canvas');sky.width=512;sky.height=256;const ctx=sky.getContext('2d');const grad=ctx.createLinearGradient(0,0,0,256);
 grad.addColorStop(0,'#9dc5dd');grad.addColorStop(.55,'#edf7fc');grad.addColorStop(.56,'#818f97');grad.addColorStop(1,'#9da5a4');ctx.fillStyle=grad;ctx.fillRect(0,0,512,256);
 ctx.fillStyle='#fafcfc';ctx.fillRect(50,40,75,92);ctx.fillStyle='#526b7a';ctx.fillRect(270,100,40,65);ctx.fillRect(405,88,65,77);
 const skyTex=new THREE.CanvasTexture(sky);skyTex.mapping=THREE.EquirectangularReflectionMapping;skyTex.colorSpace=THREE.SRGBColorSpace;
 const pm=new THREE.PMREMGenerator(renderer);scene.environment=pm.fromEquirectangular(skyTex).texture;pm.dispose();skyTex.dispose();
 const controls=new OrbitControls(camera,canvas);controls.enableDamping=false;controls.enablePan=true;controls.minDistance=.12;controls.maxDistance=600;controls.minPolarAngle=.025;controls.maxPolarAngle=Math.PI-.025;
 const gltf=await new GLTFLoader().loadAsync(data.model.url);const model=gltf.scene;scene.add(model);model.updateMatrixWorld(true);
 const glassRecords=[],sheetMaterials=new Map();let glassMode='baseline';
 model.traverse(n=>{if(n.isMesh&&['FacadeGlass','CornerGlass'].includes(n.material?.name)){
  if(!sheetMaterials.has(n.material))sheetMaterials.set(n.material,createFacadeSheetMaterial(THREE,n.material.name));
  glassRecords.push({node:n,original:n.material,sheet:sheetMaterials.get(n.material),visible:n.visible});
 }});
 if(!glassRecords.length)throw Error('Exterior glass selection is empty');
 function setGlass(mode){
  if(!['baseline','sheet','zero','hidden'].includes(mode))throw Error('Unknown glass mode');
  const wasHidden=glassMode==='hidden';glassMode=mode;
  for(const g of glassRecords){
   g.node.material=mode==='baseline'?g.original:g.sheet;g.sheet.userData.optical.strength.value=mode==='zero'?0:1.5;
   if(mode==='hidden'){if(!wasHidden)g.beforeHidden=g.node.visible;g.node.visible=false;}
   else if(wasHidden)g.node.visible=g.beforeHidden;
  }
  document.querySelector('#glass-before')?.setAttribute('aria-pressed',String(mode==='baseline'));
  invalidate();
 }
 const savedMaterials=new Map();model.traverse(n=>{if(n.isMesh&&!savedMaterials.has(n.material))savedMaterials.set(n.material,n.material.clone())});
 function setBefore(before){for(const [mat,saved] of savedMaterials){mat.copy(saved);if(before){const origin=mat.userData?.origin_material||mat.name;const old=data.model.baseline_materials.find(x=>x.name===origin);if(old){const p=old.pbrMetallicRoughness;mat.color.fromArray(p.baseColorFactor);mat.opacity=p.baseColorFactor?.[3]??1;mat.metalness=p.metallicFactor??1;mat.roughness=p.roughnessFactor??1;mat.map=null;mat.normalMap=null;mat.roughnessMap=null;mat.metalnessMap=null;mat.normalScale.set(1,1);}}mat.needsUpdate=true}invalidate();}
 let meshes=0;model.traverse(n=>{if(n.isMesh){meshes++;n.castShadow=!n.material?.transparent;n.receiveShadow=true}});
 const floorSelect=document.querySelector('#floor');for(let i=0;i<floorCount;i++){const o=document.createElement('option');o.value=i;o.textContent=i===0?'Térreo':`Andar ${i}`;floorSelect.appendChild(o)}floorSelect.value='1';
 let mode='overview',fly=false,dragging=false,renderCount=0,framePending=false,lastTime=0,raf=0;
 const keys=new Set();const forward=new THREE.Vector3(),right=new THREE.Vector3(),up=new THREE.Vector3(0,1,0);
 function draw(){renderer.render(scene,camera);renderCount++}
 function invalidate(){if(framePending)return;framePending=true;requestAnimationFrame(()=>{framePending=false;draw()})}
 function floorY(i){return i===0?0:6+(i-1)*3.6}
 function setVisibility(view,i){model.traverse(n=>{if(!n.isMesh)return;const m=n.name.match(/^Floor_(\d\d)_/);const f=m?Number(m[1]):-1;
   let visible=true;
   if(view==='lobby')visible=f===0;
   if(view==='office')visible=f===i;
   if(view==='stairs')visible=f===i;
   if(view==='roof')visible=f>=floorCount-2||n.name.startsWith('Roof');
   if(['lobby','office','stairs'].includes(view)&&n.material?.transparent)visible=false;
   n.visible=visible;
 })}
 function disableFly(){fly=false;keys.clear();dragging=false;controls.enabled=true;cancelAnimationFrame(raf);document.querySelector('#fly').setAttribute('aria-pressed','false')}
 function setView(view){disableFly();mode=view;const i=Number(floorSelect.value),y=floorY(i);setVisibility(view,i);camera.up.set(0,1,0);
   let pos,target;
   if(view==='overview'){pos=[64,32,80];target=[0,20.5,0]}
   else if(view==='corner'){pos=[25,20,28];target=[10.2,18,11.0]}
   else if(view==='material'){pos=[1.2,17.45,15.0];target=[0,17.02,12.36]}
   else if(view==='glass'){pos=[8,19,19];target=[5,18.4,12.0]}
   else if(view==='entrance'){pos=[24,12,34];target=[0,3,7]}
   else if(view==='lobby'){pos=[22,20,24];target=[0,1,-.5]}
   else if(view==='office'){pos=[23,y+23,26];target=[0,y+1,0]}
   else if(view==='stairs'){pos=[-8.9,y+6.8,-10.8];target=[-9,y+1.3,-4.2]}
   else if(view==='roof'){pos=[31,roofY+26,36];target=[0,roofY+.7,0]}
   else throw Error('Unknown view '+view);
   camera.position.set(...pos);controls.target.set(...target);camera.lookAt(controls.target);
   sun.target.position.set(...target);sun.position.set(target[0]-30,target[1]+65,target[2]+32);
   // Only this close needs the fine frustum; the rest retains the delivered04 presentation.
   const shadowSize=view==='material'?4096:2048;
   if(sun.shadow.mapSize.x!==shadowSize){sun.shadow.map?.dispose();sun.shadow.map=null;sun.shadow.mapSize.set(shadowSize,shadowSize);}
   sun.shadow.normalBias=view==='material'?.0025:.035;sun.shadow.bias=view==='material'?-.00002:-.00012;
   const span=view==='overview'?43:view==='material'?3:view==='stairs'?10:25;
   sun.shadow.camera.near=view==='material'?45:.2;sun.shadow.camera.far=view==='material'?105:300;
   sun.shadow.camera.left=-span;sun.shadow.camera.right=span;sun.shadow.camera.top=span;sun.shadow.camera.bottom=-span;sun.shadow.camera.updateProjectionMatrix();
   controls.update();invalidate();
   document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===view)));
   document.querySelector('#mode').textContent=view==='overview'?'Térreo + 9 andares · fachada revisada · sem marquise e sem faixa de grelhas':`${view==='office'?'Escritório':view==='stairs'?'Escada contínua':view==='lobby'?'Lobby':view==='roof'?'Cobertura':view==='corner'?'Detalhe da fachada':view==='material'?'Acabamento próximo':view==='glass'?'Vidro da fachada · material apenas desta inspeção':'Entrada'}${['office','stairs'].includes(view)?' · '+floorSelect.selectedOptions[0].textContent:''} · estudo para revisão`;
 }
 controls.addEventListener('change',invalidate);
 document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>setView(b.dataset.view)));
 document.querySelector('#glass-before').addEventListener('click',()=>setGlass(glassMode==='baseline'?'sheet':'baseline'));
 floorSelect.addEventListener('change',()=>setView(mode==='stairs'?'stairs':Number(floorSelect.value)===0?'lobby':'office'));
 function tick(t){if(!fly)return;const dt=Math.min((t-lastTime)/1000,.04);lastTime=t;const speed=(keys.has('ShiftLeft')||keys.has('ShiftRight')?20:5)*dt;
   camera.getWorldDirection(forward);right.crossVectors(forward,up).normalize();
   if(keys.has('KeyW'))camera.position.addScaledVector(forward,speed);if(keys.has('KeyS'))camera.position.addScaledVector(forward,-speed);
   if(keys.has('KeyD'))camera.position.addScaledVector(right,speed);if(keys.has('KeyA'))camera.position.addScaledVector(right,-speed);
   if(keys.has('KeyE'))camera.position.y+=speed;if(keys.has('KeyQ'))camera.position.y-=speed;
   draw();raf=requestAnimationFrame(tick)
 }
 document.querySelector('#fly').addEventListener('click',()=>{if(fly){disableFly();camera.getWorldDirection(forward);controls.target.copy(camera.position).addScaledVector(forward,5);controls.update();invalidate();return}
   fly=true;controls.enabled=false;keys.clear();document.querySelector('#fly').setAttribute('aria-pressed','true');canvas.focus();lastTime=performance.now();raf=requestAnimationFrame(tick)
 });
 canvas.addEventListener('pointerdown',e=>{if(!fly||e.button!==0)return;dragging=true;canvas.setPointerCapture(e.pointerId)});
 canvas.addEventListener('pointerup',()=>dragging=false);
 canvas.addEventListener('pointermove',e=>{if(!fly||!dragging)return;const q=new THREE.Euler().setFromQuaternion(camera.quaternion,'YXZ');q.y-=e.movementX*.003;q.x=THREE.MathUtils.clamp(q.x-e.movementY*.003,-1.55,1.55);camera.quaternion.setFromEuler(q)});
 window.addEventListener('keydown',e=>{if(e.code==='Escape'&&fly){document.querySelector('#fly').click();return}if(!fly||!['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE','ShiftLeft','ShiftRight'].includes(e.code))return;e.preventDefault();keys.add(e.code)});
 window.addEventListener('keyup',e=>keys.delete(e.code));window.addEventListener('blur',()=>{keys.clear();dragging=false});
 function resizeViewer(){camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);invalidate()}
 window.addEventListener('resize',resizeViewer);
 // Loading the GLB is asynchronous: a resize may predate the handler above.
 resizeViewer();setView('overview');setGlass('sheet');document.querySelector('#status').hidden=true;
 window.__modelViewerState={loaded:true,meshes,floors:floorCount,sha256:data.model.sha256};
 window.__modelViewerTest={setGlass,glassRecords,get glassMode(){return glassMode},setView,setBefore,errors,renderer,controls,camera,scene,model,THREE,get mode(){return mode},get fly(){return fly},get keys(){return [...keys]},get renderCount(){return renderCount}};
}catch(e){errors.push(String(e.stack||e));document.querySelector('#status').textContent='Falha ao abrir o modelo: '+String(e);window.__modelViewerTest={errors}}
})();
