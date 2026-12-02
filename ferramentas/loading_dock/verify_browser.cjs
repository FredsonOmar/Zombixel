/* Exact local adapter to the inspected prior launcher acceptance suite. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../bus_shelter/verify_browser.cjs'),'utf8');
const replacements=[
 ['output/bus-shelter','output/loading-dock'],
 ['assets/environment_3d/bus_shelter/ponto_onibus.asset.json','assets/environment_3d/loading_dock/plataforma_carga.asset.json'],
 ['Abrir modelo Ponto de onibus.vbs','Abrir modelo Plataforma de carga.vbs'],
 ['Bus shelter QA timeout','Loading dock QA timeout'],
 ['const before=Date.now()/1000;',"const before=Date.now()/1000;const endpoint=path.join(out,'browser-profile','DevToolsActivePort');if(fs.existsSync(endpoint))fs.unlinkSync(endpoint);"],
 ['assert.equal(child.exitCode,0);assert(!alive(state.server_pid));assert(!alive(state.browser_pid));','await until(()=>!alive(state.server_pid)&&!alive(state.browser_pid));assert.equal(child.exitCode,0);assert(!alive(state.server_pid));assert(!alive(state.browser_pid));']
];
for(const [from,to] of replacements){
 if(!source.includes(from))throw Error('Acceptance helper changed: '+from);
 source=source.split(from).join(to);
}
// Executable source is exclusively the inspected project-owned test module;
// only fixed literal path mappings enter it, never user/web data.
new Function('require','__dirname',source)(require,__dirname);
