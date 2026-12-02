/* Exercise the real catch-basin launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/concrete-storm-drain-catch-basin'],
 ['tools.rural_watermill.review','tools.concrete_storm_drain_catch_basin.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/concrete_storm_drain_catch_basin/caixa_pluvial_grelhada.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Caixa pluvial grelhada.vbs'],
 ["includes('rural_watermill')","includes('concrete_storm_drain_catch_basin')"],
 ["model:'rural-watermill'","model:'concrete-storm-drain-catch-basin'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);