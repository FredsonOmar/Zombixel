/* Exercise the real enclosure launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/outdoor-volleyball-court'],
 ['tools.rural_watermill.review','tools.outdoor_volleyball_court.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/outdoor_volleyball_court/quadra_volei.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Quadra de volei.vbs'],
 ["includes('rural_watermill')","includes('outdoor_volleyball_court')"],
 ["model:'rural-watermill'","model:'outdoor-volleyball-court'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);