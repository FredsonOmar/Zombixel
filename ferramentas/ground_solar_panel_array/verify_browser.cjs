/* Exercise the real enclosure launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/ground-solar-panel-array'],
 ['tools.rural_watermill.review','tools.ground_solar_panel_array.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/ground_solar_panel_array/paineis_solares_solo.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Paineis solares de solo.vbs'],
 ["includes('rural_watermill')","includes('ground_solar_panel_array')"],
 ["model:'rural-watermill'","model:'ground-solar-panel-array'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);