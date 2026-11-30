/* Reuse the complete existing real-launcher/browser acceptance, read-only. */
const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [oldValue,newValue] of [
 ['concrete-box-culvert','bulk-material-storage-bays'],
 ['concrete_box_culvert','bulk_material_storage_bays'],
 ['bueiro_concreto.glb','baias_agregados.glb'],
 ['Abrir modelo Bueiro de concreto.vbs','Abrir modelo Baias de agregados.vbs']]){
 assert(source.includes(oldValue),'Shared acceptance contract changed: '+oldValue);
 source=source.split(oldValue).join(newValue);
}
module._compile(source,__filename);
