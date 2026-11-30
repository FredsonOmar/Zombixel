/* Configure the real-launcher harness; never edit another asset's tests. */
const fs=require('fs'),path=require('path'),assert=require('assert');
let source=fs.readFileSync(path.resolve(__dirname,'../concrete_box_culvert/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
function replace(before,after){assert(source.includes(before),'Acceptance contract changed: '+before);source=source.split(before).join(after)}
for(const [before,after] of [['concrete-box-culvert','industrial-generator-enclosure'],['concrete_box_culvert','industrial_generator_enclosure'],['bueiro_concreto.glb','gerador_carenado.glb'],['Abrir modelo Bueiro de concreto.vbs','Abrir modelo Gerador carenado.vbs']])replace(before,after);
const identityCode=`
function identity(pid){
 const result=spawnSync('powershell.exe',['-NoProfile','-Command',\`$p=Get-CimInstance Win32_Process -Filter 'ProcessId = \${Number(pid)}'; if($p){$p | Select-Object ProcessId,CreationDate,ExecutablePath,CommandLine | ConvertTo-Json -Compress}\`],{windowsHide:true,encoding:'utf8'});
 if(result.status!==0)throw Error('Process identity failed: '+result.stderr);
 return result.stdout.trim()?JSON.parse(result.stdout):null;
}
function equalIdentity(a,b){return !!a&&!!b&&a.ProcessId===b.ProcessId&&a.CreationDate===b.CreationDate&&a.ExecutablePath===b.ExecutablePath&&a.CommandLine===b.CommandLine}
function sameProcess(original){return equalIdentity(original,identity(original.ProcessId))}
const owned=new Map();
`;
replace("function alive(pid){return spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true}).status===0}",identityCode+"function alive(pid){return owned.has(pid)&&sameProcess(owned.get(pid))}");
replace("state=await until(()=>fresh(before));console.log('SESSION',JSON.stringify(state));",`state=await until(()=>fresh(before));console.log('SESSION',JSON.stringify(state));
   const server=identity(state.server_pid),browserProcess=identity(state.browser_pid);
   assert(server&&browserProcess);assert(server.CommandLine.includes('industrial_generator_enclosure')&&browserProcess.CommandLine.includes(state.profile));
   assert(/pythonw?\\.exe$/i.test(server.ExecutablePath)&&/msedge\\.exe$/i.test(browserProcess.ExecutablePath));
   const creationSeconds=value=>Number(/\\/Date\\((\\d+)\\)\\//.exec(value)?.[1])/1000;
   for(const process of [server,browserProcess]){const born=creationSeconds(process.CreationDate);assert(Number.isFinite(born)&&born>=before-3&&born<=Date.now()/1000+1,'Process outside launch interval')}
   owned.set(state.server_pid,server);owned.set(state.browser_pid,browserProcess);`);
replace("if(mode==='crash')assert.equal(spawnSync", "if(mode==='crash'){assert(sameProcess(owned.get(state.browser_pid)),'Refuse terminating changed browser identity');assert.equal(spawnSync");
replace("{windowsHide:true}).status,0);\n   else await page.close();","{windowsHide:true}).status,0);}\n   else await page.close();");
replace("if(state&&!read().closed_at)spawnSync", "if(state&&owned.has(state.browser_pid)&&sameProcess(owned.get(state.browser_pid))&&!read().closed_at)spawnSync");
replace("launcher_exit:child.exitCode,sha256:state.sha256", "launcher_exit:child.exitCode,sha256:state.sha256,server_identity:owned.get(state.server_pid),browser_identity:owned.get(state.browser_pid)");
const controls=`
 const oldProcess={ProcessId:42,CreationDate:'/Date(1)/',ExecutablePath:'edge.exe',CommandLine:'profile=owned'};
 assert(equalIdentity(oldProcess,{...oldProcess}));
 assert(!equalIdentity(oldProcess,{...oldProcess,CreationDate:'/Date(2)/'}));
 assert(!equalIdentity(oldProcess,{...oldProcess,CommandLine:'profile=foreign'}));
 assert(!equalIdentity(oldProcess,{...oldProcess,ExecutablePath:'shell.exe'}));
 assert(!equalIdentity(oldProcess,null));
 console.log('Process identity controls PASS: same, reused PID, foreign profile, wrong executable, absent');
`;
replace('endpointTests();\n const model=', 'endpointTests();\n'+controls+' const model=');
module._compile(source,__filename);
