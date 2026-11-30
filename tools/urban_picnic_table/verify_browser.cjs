/* Canonical picnic-table launcher acceptance; source helper stays read-only. */
const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [oldValue,newValue] of [
 ['concrete-box-culvert','urban-picnic-table'],
 ['concrete_box_culvert','urban_picnic_table'],
 ['bueiro_concreto.glb','mesa_piquenique.glb'],
 ['Abrir modelo Bueiro de concreto.vbs','Abrir modelo Mesa de piquenique.vbs']]){
 assert(source.includes(oldValue),'Shared acceptance contract changed: '+oldValue);
 source=source.split(oldValue).join(newValue);
}
module._compile(source,__filename);
