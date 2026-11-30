/* Reuse all glass/window/hardware QA and capture the existing internal shell. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../v11/verify_browser.cjs'),'utf8');
const maps=[
 ['output/soviet-grocery-store/v11-all-glass/review','output/soviet-grocery-store/v12-white-interior/review-a'],
 ['output/soviet-grocery-store/v11-all-glass/candidate/soviet_grocery_store_v11.asset.json','output/soviet-grocery-store/v12-white-interior/candidate-a/soviet_grocery_store_v12.asset.json'],
 ['Revisar mercearia todos vidros v11.vbs','Revisar mercearia interior branco v12.vbs'],
 ["['display-outside','display-inside','side-outside','side-inside']","['display-outside','display-inside','side-outside','side-inside','interior-room','interior-back']"]
];
for(const [a,b] of maps){if(source.split(a).length!==2)throw Error('Interior QA anchor drift: '+a);source=source.replace(a,b)}
// Fixed local project-owned source only; no remote/user data is executed.
new Function('__dirname','require',source)(__dirname,require);
