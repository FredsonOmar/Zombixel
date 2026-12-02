/* Baseline model in exactly the same neutral inspection presentation. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'verify_browser.cjs'),'utf8');
const maps=[
 ['output/soviet-grocery-store/v12-white-interior/review-a','output/soviet-grocery-store/v12-white-interior/before-neutral'],
 ['output/soviet-grocery-store/v12-white-interior/candidate-a/soviet_grocery_store_v12.asset.json','output/soviet-grocery-store/v11-all-glass/candidate/soviet_grocery_store_v11.asset.json']
];
for(const [a,b] of maps){if(source.split(a).length!==2)throw Error('Baseline adapter anchor drift: '+a);source=source.replace(a,b)}
// Executes only the fixed project QA file with literal path replacements;
// no user, web, model metadata or remote strings become executable code.
new Function('__dirname','require',source)(__dirname,require);
