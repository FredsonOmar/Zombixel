/* Exercise the real observatory launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/small-astronomical-observatory'],
 ['tools.rural_watermill.review','tools.small_astronomical_observatory.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/small_astronomical_observatory/observatorio_compacto.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Observatorio compacto.vbs'],
 ["includes('rural_watermill')","includes('small_astronomical_observatory')"],
 ["model:'rural-watermill'","model:'small-astronomical-observatory'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
// GLTFLoader renders each material primitive as a THREE.Mesh. The dome has
// two primitives; five glTF meshes legitimately produce six render meshes.
for(const [oldValue,newValue] of [
 [' let stableModel,stablePage;',` const bytes=fs.readFileSync(modelPath);const doc=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)).toString('utf8'));
 const renderMeshes=doc.meshes.reduce((n,m)=>n+m.primitives.length,0);
 assert.equal(doc.meshes.length,expected.meshes);
 let stableModel,stablePage;`],
 ['__modelViewerState.meshes),expected.meshes','__modelViewerState.meshes),renderMeshes'],
 ['meshes:expected.meshes,orbit:true','meshes:renderMeshes,glb_meshes:expected.meshes,orbit:true']]){
 assert.equal(source.split(oldValue).length-1,1,'Primitive-count contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);