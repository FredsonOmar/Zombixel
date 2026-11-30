/* The inspected local lifecycle QA is adapted with literal owned paths only. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../verify_browser.cjs'),'utf8');
const replacements=[
 ["path.resolve(__dirname,'../..'),out=path.join(root,'output/soviet-grocery-store')","path.resolve(__dirname,'../../..'),out=path.join(root,'output/soviet-grocery-store/v5-no-blue/review')"],
 ["assets/environment_3d/soviet_grocery_store/soviet_grocery_store.asset.json","output/soviet-grocery-store/v5-no-blue/candidate/soviet_grocery_store_v5.asset.json"],
 ['Abrir modelo Mercearia soviética.vbs','Revisar mercearia sem rabisco.vbs']
];
for(const [a,b] of replacements){if(source.split(a).length!==2)throw Error('QA path anchor changed: '+a);source=source.replace(a,b)}
// Windows may retain an exiting process briefly after taskkill reports success.
// Require eventual absence of this exact owned PID, not an immediate snapshot;
// the original suite still separately requires supervisor and listener cleanup.
const instant="assert(!remains.stdout.includes('\"'+String(state.browser_pid)+'\"'),`Owned browser process survived forced close: ${killed.stdout} ${killed.stderr}`);";
if(source.split(instant).length!==2)throw Error('Crash absence assertion anchor changed');
source=source.replace(instant,"await until(()=>{const now=spawnSync('C:/Windows/System32/tasklist.exe',['/FI','PID eq '+String(state.browser_pid),'/FO','CSV','/NH'],{encoding:'utf8'});return !now.stdout.includes('\"'+String(state.browser_pid)+'\"')});");
// No remote or user-provided data is executed; only the known local QA module.
new Function('__dirname','require',source)(__dirname,require);
