/* Bind the previously exercised lifecycle QA to only the current v4 candidate. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../verify_browser.cjs'),'utf8');
const replacements=[
 ["path.resolve(__dirname,'../..'),out=path.join(root,'output/soviet-grocery-store')","path.resolve(__dirname,'../../..'),out=path.join(root,'output/soviet-grocery-store/v4-localized-finish/review')"],
 ["assets/environment_3d/soviet_grocery_store/soviet_grocery_store.asset.json","output/soviet-grocery-store/v4-localized-finish/candidate-d/soviet_grocery_store_v4.asset.json"],
 ['Abrir modelo Mercearia soviética.vbs','Revisar mercearia v4.vbs']
];
for(const [a,b] of replacements){if(source.split(a).length!==2)throw Error('QA path anchor changed: '+a);source=source.replace(a,b)}
// This loads only the inspected local QA source and literal path overrides.
// No user/remote data or content from model manifests is evaluated as code.
new Function('__dirname','require',source)(__dirname,require);
