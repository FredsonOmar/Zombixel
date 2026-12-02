/* Exercise the real fire-station launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/small-two-bay-fire-station'],
 ['tools.rural_watermill.review','tools.small_two_bay_fire_station.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/small_two_bay_fire_station/quartel_bombeiros.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Quartel de bombeiros.vbs'],
 ["includes('rural_watermill')","includes('small_two_bay_fire_station')"],
 ["model:'rural-watermill'","model:'small-two-bay-fire-station'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);