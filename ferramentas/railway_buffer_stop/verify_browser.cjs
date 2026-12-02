/* Canonical buffer-stop launcher acceptance; source helper stays read-only. */
const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [oldValue,newValue] of [
 ['concrete-box-culvert','railway-buffer-stop'],
 ['concrete_box_culvert','railway_buffer_stop'],
 ['bueiro_concreto.glb','batente_ferroviario.glb'],
 ['Abrir modelo Bueiro de concreto.vbs','Abrir modelo Batente ferroviario.vbs']]){
 assert(source.includes(oldValue),'Shared acceptance contract changed: '+oldValue);
 source=source.split(oldValue).join(newValue);
}
module._compile(source,__filename);
