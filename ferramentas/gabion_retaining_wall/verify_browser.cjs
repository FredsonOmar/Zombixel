/* Reuse the real launcher/browser acceptance suite, with explicit target checks. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/gabion-retaining-wall'],
 ['tools.rural_watermill.review','tools.gabion_retaining_wall.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/gabion_retaining_wall/muro_gabiao.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Muro de gabiao.vbs'],
 ["includes('rural_watermill')","includes('gabion_retaining_wall')"],
 ["model:'rural-watermill'","model:'gabion-retaining-wall'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);
 source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);
