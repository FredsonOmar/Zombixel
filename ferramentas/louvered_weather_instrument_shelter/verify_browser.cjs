/* Exercise the real louvered-shelter launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/louvered-weather-instrument-shelter'],
 ['tools.rural_watermill.review','tools.louvered_weather_instrument_shelter.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/louvered_weather_instrument_shelter/abrigo_instrumentos_venezianas.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Abrigo de instrumentos.vbs'],
 ["includes('rural_watermill')","includes('louvered_weather_instrument_shelter')"],
 ["model:'rural-watermill'","model:'louvered-weather-instrument-shelter'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);