/* Reuse the real-launcher acceptance without editing shared lifecycle. */
const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [oldValue,newValue] of [
 ['concrete-box-culvert','masonry-arch-bridge'],
 ['concrete_box_culvert','masonry_arch_bridge'],
 ['bueiro_concreto.glb','ponte_alvenaria_arco.glb'],
 ['Abrir modelo Bueiro de concreto.vbs','Abrir modelo Ponte de alvenaria em arco.vbs']]){
 assert(source.includes(oldValue),'Shared acceptance contract changed: '+oldValue);
 source=source.split(oldValue).join(newValue);
}
module._compile(source,__filename);
