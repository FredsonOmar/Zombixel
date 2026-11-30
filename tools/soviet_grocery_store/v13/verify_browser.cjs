/* Exercise actual launcher, all existing glass/inside tests and finish cameras. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../v12/verify_browser.cjs'),'utf8');
const maps=[
 ['output/soviet-grocery-store/v12-white-interior/review-a','output/soviet-grocery-store/v13-exterior-finish/review-b'],
 ['output/soviet-grocery-store/v12-white-interior/candidate-a/soviet_grocery_store_v12.asset.json','output/soviet-grocery-store/v13-exterior-finish/candidate-b/soviet_grocery_store_v13.asset.json'],
 ['Revisar mercearia interior branco v12.vbs','Revisar mercearia acabamento externo v13.vbs'],
 ["['display-outside','display-inside','side-outside','side-inside','interior-room','interior-back']","['display-outside','display-inside','side-outside','side-inside','interior-room','interior-back','finish-front','finish-base']"]
];
for(const [a,b] of maps){if(source.split(a).length!==2)throw Error('Exterior QA anchor drift: '+a);source=source.replace(a,b)}
// Only fixed inspected local project scripts and literal replacements execute.
// No remote source, model fields, user strings or other untrusted data are code.
new Function('__dirname','require',source)(__dirname,require);
