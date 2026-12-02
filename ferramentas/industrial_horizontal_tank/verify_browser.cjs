/* Reuse the real culvert lifecycle acceptance without modifying its files. */
const fs=require('fs'),path=require('path'),assert=require('assert');
const template=path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs');
let source=fs.readFileSync(template,'utf8');
for(const [oldValue,newValue] of [
 ['concrete-box-culvert','industrial-horizontal-tank'],
 ['concrete_box_culvert','industrial_horizontal_tank'],
 ['bueiro_concreto.glb','reservatorio_horizontal.glb'],
 ['Abrir modelo Bueiro de concreto.vbs','Abrir modelo Reservatorio horizontal.vbs']]){
 assert(source.includes(oldValue),'Shared acceptance contract changed: '+oldValue);
 source=source.split(oldValue).join(newValue);
}
module._compile(source,__filename);
