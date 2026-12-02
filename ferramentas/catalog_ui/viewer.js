
(async()=>{
 const $=s=>document.querySelector(s), status=$('#status'), viewer=$('#viewer');
 const errors=[]; window.addEventListener('error',e=>errors.push(String(e.message||e.error)));
 window.addEventListener('unhandledrejection',e=>errors.push(String(e.reason)));


 try{
   const modelData=JSON.parse($('#viewer-models').textContent);
   const runtime=await import('/ui/vendor.js');
   const {THREE,OrbitControls,GLTFLoader}=runtime;
   const scene=new THREE.Scene();scene.background=new THREE.Color('#ffffff');
   const camera=new THREE.PerspectiveCamera(34,1,.01,1000);
   const renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});
   renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
   renderer.outputColorSpace=THREE.SRGBColorSpace;
   renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.12;
   renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
   renderer.domElement.setAttribute('aria-label','Modelo 3D. Arraste para girar e use o scroll para zoom.');
   renderer.domElement.tabIndex=0;viewer.insertBefore(renderer.domElement,status);
   scene.add(new THREE.HemisphereLight(0xffffff,0x78856e,2.0));
   const key=new THREE.DirectionalLight(0xfff5df,3.2);key.position.set(-5,10,7);key.castShadow=true;
   key.shadow.mapSize.set(1024,1024);key.shadow.camera.left=-12;key.shadow.camera.right=12;key.shadow.camera.top=12;key.shadow.camera.bottom=-12;key.shadow.bias=-.0003;scene.add(key);
   const fill=new THREE.DirectionalLight(0xdde9ff,1.2);fill.position.set(6,5,-7);scene.add(fill);
   const ground=new THREE.Mesh(new THREE.PlaneGeometry(200,200),new THREE.MeshStandardMaterial({color:'#ffffff',roughness:1}));
   ground.rotation.x=-Math.PI/2;ground.position.y=-.012;ground.receiveShadow=true;scene.add(ground);
   const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.dampingFactor=.075;controls.enablePan=false;controls.autoRotate=false;controls.minPolarAngle=.035;controls.maxPolarAngle=Math.PI/2-.035;
   const loader=new GLTFLoader();let current=null,currentSlug='',radius=1,height=1,targetY=.5,fitDistance=4;
   const tabList=$('#model-tabs');
   for(const [slug,data] of Object.entries(modelData)){
     const button=document.createElement('button');button.type='button';button.dataset.model=slug;button.textContent=data.label;button.setAttribute('aria-pressed','false');tabList.append(button);
   }
   function setView(view){
     controls.target.set(0,targetY,0);
     if(view==='front'){camera.up.set(0,1,0);camera.position.set(0,targetY+fitDistance*.18,fitDistance)}
     else if(view==='top'){camera.up.set(0,0,-1);camera.position.set(.001,targetY+fitDistance,.001)}
     else{camera.up.set(0,1,0);camera.position.set(fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69)}
     camera.lookAt(controls.target);controls.update();
     document.querySelectorAll('.views button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===view)));
   }
   async function selectModel(slug){
     if(!modelData[slug])return;
     status.classList.remove('error');status.textContent='Carregando '+modelData[slug].label+'…';status.hidden=false;
     const response=await fetch(modelData[slug].url);if(!response.ok)throw Error('GLB HTTP '+response.status);
     const data=await response.arrayBuffer();
     const gltf=await new Promise((resolve,reject)=>loader.parse(data,'',resolve,reject));
     if(current)scene.remove(current);
     current=gltf.scene;currentSlug=slug;
     const bounds=new THREE.Box3().setFromObject(current);const center=bounds.getCenter(new THREE.Vector3());
     current.position.x-=center.x;current.position.z-=center.z;current.position.y-=bounds.min.y;
     current.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true}});
     scene.add(current);
     const fitted=new THREE.Box3().setFromObject(current);const size=fitted.getSize(new THREE.Vector3());
     height=Math.max(size.y,.1);radius=Math.max(fitted.getBoundingSphere(new THREE.Sphere()).radius,.2);targetY=height*.48;
     const vfov=THREE.MathUtils.degToRad(camera.fov),hfov=2*Math.atan(Math.tan(vfov/2)*camera.aspect);
     fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;
     camera.near=Math.max(radius/1000,.005);camera.far=radius*80;camera.updateProjectionMatrix();
     controls.minDistance=Math.max(radius*1.05,fitDistance*.18,.12);controls.maxDistance=Math.max(fitDistance*8,2);controls.target.set(0,targetY,0);
     $('#model-title').textContent=modelData[slug].label;$('#model-description').textContent=modelData[slug].description;
     $('#model-count').textContent=String(Object.keys(modelData).indexOf(slug)+1)+' / '+Object.keys(modelData).length+' modelos';
     document.querySelectorAll('.model-tabs button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.model===slug)));
     setView('three-quarter');status.hidden=true;
     window.__modelViewerState={slug,meshes:0,loaded:true};current.traverse(n=>{if(n.isMesh)window.__modelViewerState.meshes++});
   }
   tabList.addEventListener('click',e=>{const b=e.target.closest('button[data-model]');if(b)selectModel(b.dataset.model).catch(showError)});
   document.querySelector('.views').addEventListener('click',e=>{const b=e.target.closest('button[data-view]');if(b)setView(b.dataset.view==='reset'?'three-quarter':b.dataset.view)});
   function showError(error){status.hidden=false;status.classList.add('error');status.textContent='Não foi possível carregar o modelo: '+String(error?.message||error);errors.push(String(error));}
   let framePending=false,renderCount=0;
   function invalidate(){if(framePending)return;framePending=true;requestAnimationFrame(renderFrame)}
   function renderFrame(){framePending=false;controls.update();renderer.render(scene,camera);renderCount++}
   controls.addEventListener('change',invalidate);
   function resize(){const r=viewer.getBoundingClientRect();if(r.width<1||r.height<1)return;renderer.setSize(r.width,r.height,false);camera.aspect=r.width/r.height;camera.updateProjectionMatrix();invalidate()}
   new ResizeObserver(resize).observe(viewer);resize();
   await selectModel(Object.keys(modelData)[0]);
   window.__modelViewerTest={selectModel,setView,errors,renderer,controls,camera,scene,get renderCount(){return renderCount}};
 }catch(error){status.hidden=false;status.classList.add('error');status.textContent='Erro ao iniciar o visualizador: '+String(error?.message||error);errors.push(String(error));window.__modelViewerTest={errors};}
})();
