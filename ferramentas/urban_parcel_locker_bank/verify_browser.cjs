/* Exercise the real enclosure launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/urban-parcel-locker-bank'],
 ['tools.rural_watermill.review','tools.urban_parcel_locker_bank.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/urban_parcel_locker_bank/armario_encomendas.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Armario de encomendas.vbs'],
 ["includes('rural_watermill')","includes('urban_parcel_locker_bank')"],
 ["model:'rural-watermill'","model:'urban-parcel-locker-bank'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);