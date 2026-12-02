/* Exercise the real irrigation-flume launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/elevated-irrigation-flume'],
 ['tools.rural_watermill.review','tools.elevated_irrigation_flume.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/elevated_irrigation_flume/canaleta_irrigacao_elevada.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Canaleta elevada de irrigacao.vbs'],
 ["includes('rural_watermill')","includes('elevated_irrigation_flume')"],
 ["model:'rural-watermill'","model:'elevated-irrigation-flume'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);