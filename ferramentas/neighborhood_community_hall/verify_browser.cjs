/* Exercise the real community-hall launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/neighborhood-community-hall'],
 ['tools.rural_watermill.review','tools.neighborhood_community_hall.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/neighborhood_community_hall/centro_comunitario_bairro.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Centro comunitario.vbs'],
 ["includes('rural_watermill')","includes('neighborhood_community_hall')"],
 ["model:'rural-watermill'","model:'neighborhood-community-hall'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);