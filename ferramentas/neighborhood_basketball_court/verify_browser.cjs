/* Court-specific configuration of the proven real-launcher acceptance. */
const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [oldValue,newValue] of [
 ['concrete-box-culvert','neighborhood-basketball-court'],
 ['concrete_box_culvert','neighborhood_basketball_court'],
 ['bueiro_concreto.glb','quadra_basquete.glb'],
 ['Abrir modelo Bueiro de concreto.vbs','Abrir modelo Quadra de basquete.vbs']]){
 assert(source.includes(oldValue),'Shared acceptance contract changed: '+oldValue);
 source=source.split(oldValue).join(newValue);
}
module._compile(source,__filename);
