/* Reuse inspected v7 QA, including per-primitive render count and cleanup. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../v7/verify_browser.cjs'),'utf8');
const replacements=[
 ['output/soviet-grocery-store/v7-door-metal/review','output/soviet-grocery-store/v8-entrance/review-c'],
 ['output/soviet-grocery-store/v7-door-metal/candidate/soviet_grocery_store_v7.asset.json','output/soviet-grocery-store/v8-entrance/candidate-c/soviet_grocery_store_v8.asset.json'],
 ['Revisar mercearia entrada v7.vbs','Revisar mercearia entrada v8.vbs']
];
for(const [a,b] of replacements){if(source.split(a).length!==2)throw Error('QA anchor changed: '+a);source=source.replace(a,b)}
// Fixed project-owned QA and literal paths only; no remote/user code is evaluated.
new Function('__dirname','require',source)(__dirname,require);
