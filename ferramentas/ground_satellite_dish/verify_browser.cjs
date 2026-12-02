const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [before,after] of [["concrete-box-culvert", "ground-satellite-dish"], ["concrete_box_culvert", "ground_satellite_dish"], ["bueiro_concreto.glb", "antena_parabolica.glb"], ["Abrir modelo Bueiro de concreto.vbs", "Abrir modelo Antena parabolica.vbs"]]){assert(source.includes(before),'Shared acceptance contract changed: '+before);source=source.split(before).join(after)}
module._compile(source,__filename);
