/* Adapt the proven real-launcher acceptance without editing its source. */
const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [oldValue,newValue] of [
 ['concrete-box-culvert','truck-weighbridge'],
 ['concrete_box_culvert','truck_weighbridge'],
 ['bueiro_concreto.glb','balanca_rodoviaria.glb'],
 ['Abrir modelo Bueiro de concreto.vbs','Abrir modelo Balanca rodoviaria.vbs']]){
 assert(source.includes(oldValue),'Shared acceptance contract changed: '+oldValue);
 source=source.split(oldValue).join(newValue);
}
module._compile(source,__filename);
