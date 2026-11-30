/* Absorbing dielectric sheet approximation using the existing reflected-light lobe.
   Not traced transmission/refraction; no painted reflection, RGB tint or diffuse veil.
   The mirror carrier is internal; dielectric Fresnel is applied once through alpha.
   Mirrors the project's clear_reflective_glass shader concept, not its scene state. */
function createFacadeSheetMaterial(THREE,name){
 const optical={ior:{value:1.5},strength:{value:1.5},transmission:{value:.45}};
 const m=new THREE.MeshStandardMaterial({color:0xffffff,metalness:1,roughness:.035,transparent:true,opacity:1,side:THREE.FrontSide,depthWrite:false});
 m.name=name;m.userData={optical,method:'two-interface Fresnel alpha sheet; mirror-lobe carrier; artistic reflection gain 1.5, neutral transmission 0.45; no traced refraction or measured calibration'};
 m.onBeforeCompile=shader=>{
  shader.uniforms.sheetIOR=optical.ior;shader.uniforms.sheetReflectionGain=optical.strength;shader.uniforms.sheetTransmission=optical.transmission;
  shader.fragmentShader='uniform float sheetIOR;\nuniform float sheetReflectionGain;\nuniform float sheetTransmission;\n'+shader.fragmentShader;
  const anchor='#include <opaque_fragment>';
  if(!shader.fragmentShader.includes(anchor))throw Error('Expected Three standard output chunk missing');
  shader.fragmentShader=shader.fragmentShader.replace(anchor,`
   float glassRatio=(sheetIOR-1.0)/(sheetIOR+1.0);
   float glassF0=glassRatio*glassRatio;
   float glassNdV=clamp(abs(dot(normalize(normal),normalize(vViewPosition))),0.0,1.0);
   float glassF=glassF0+(1.0-glassF0)*pow(1.0-glassNdV,5.0);
   if(sheetIOR<=1.00001)glassF=0.0;
   glassF=2.0*glassF/(1.0+glassF);
   glassF=clamp(glassF*sheetReflectionGain,0.0,1.0);
   float transmitted=(1.0-glassF)*sheetTransmission;
   diffuseColor.a=1.0-transmitted;
   outgoingLight*=glassF/max(diffuseColor.a,0.000001);
   #include <opaque_fragment>
  `);
 };
 m.customProgramCacheKey=()=> 'commercial-dielectric-sheet-absorbing-v2';
 return m;
}
