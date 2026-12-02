/* Reuse the inspected v5 QA and owned-PID cleanup logic with literal paths. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../v5/verify_browser.cjs'),'utf8');
const map=[
 ['output/soviet-grocery-store/v5-no-blue/review','output/soviet-grocery-store/v6-reference-sign/review'],
 ['output/soviet-grocery-store/v5-no-blue/candidate/soviet_grocery_store_v5.asset.json','output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.asset.json'],
 ['Revisar mercearia sem rabisco.vbs','Revisar mercearia letreiro referencia.vbs']
];
for(const [a,b] of map){if(source.split(a).length!==2)throw Error('QA literal anchor changed: '+a);source=source.replace(a,b)}
// Evaluates only inspected project-owned QA; never remote or user-provided code.
new Function('__dirname','require',source)(__dirname,require);
