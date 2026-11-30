/* Reuse this sequence's verified browser acceptance, with explicit guardhouse paths. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../bus_shelter/verify_browser.cjs'),'utf8');
const replacements=[
 ['output/bus-shelter','output/guardhouse'],
 ['assets/environment_3d/bus_shelter/ponto_onibus.asset.json','assets/environment_3d/guardhouse/guarita.asset.json'],
 ['Abrir modelo Ponto de onibus.vbs','Abrir modelo Guarita.vbs'],
 ['Bus shelter QA timeout','Guardhouse QA timeout'],
 // Require this launch's endpoint, never the previous closed/crashed window's.
 ['const before=Date.now()/1000;',
  "const before=Date.now()/1000;const staleEndpoint=path.join(out,'browser-profile','DevToolsActivePort');if(fs.existsSync(staleEndpoint))fs.unlinkSync(staleEndpoint);"],
 // Wait for measured OS teardown rather than racing process termination.
 ['assert.equal(child.exitCode,0);assert(!alive(state.server_pid));assert(!alive(state.browser_pid));',
  'await until(()=>!alive(state.server_pid)&&!alive(state.browser_pid));assert.equal(child.exitCode,0);assert(!alive(state.server_pid));assert(!alive(state.browser_pid));']
];
for(const [from,to] of replacements){
 if(!source.includes(from))throw Error('Acceptance dependency changed: '+from);
 source=source.split(from).join(to);
}
// Only the inspected, project-owned test module and fixed literal path mappings
// are executable here; no web data, user input or arbitrary path enters source.
new Function('require','__dirname',source)(require,__dirname);
