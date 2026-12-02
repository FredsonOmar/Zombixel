const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [before,after] of [["concrete-box-culvert", "open-vehicle-wash-bay"], ["concrete_box_culvert", "open_vehicle_wash_bay"], ["bueiro_concreto.glb", "baia_lavagem.glb"], ["Abrir modelo Bueiro de concreto.vbs", "Abrir modelo Baia de lavagem.vbs"]]){assert(source.includes(before),'Shared acceptance contract changed: '+before);source=source.split(before).join(after)}
module._compile(source,__filename);
