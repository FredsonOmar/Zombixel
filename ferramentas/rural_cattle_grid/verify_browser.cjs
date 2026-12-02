const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8');
for(const [before,after] of [["concrete-box-culvert", "rural-cattle-grid"], ["concrete_box_culvert", "rural_cattle_grid"], ["bueiro_concreto.glb", "mata_burro.glb"], ["Abrir modelo Bueiro de concreto.vbs", "Abrir modelo Mata-burro rural.vbs"]]){assert(source.includes(before),'Shared acceptance contract changed: '+before);source=source.split(before).join(after)}
module._compile(source,__filename);
