/* Reuse the exercised lifecycle suite with explicit candidate-only routes. */
const loaderFs=require('fs'),loaderPath=require('path');
let suite=loaderFs.readFileSync(loaderPath.join(__dirname,'../verify_browser.cjs'),'utf8');
const substitutions=[
 ["path.resolve(__dirname,'../..'),out=path.join(root,'output/soviet-grocery-store')", "path.resolve(__dirname,'../../..'),out=path.join(root,'output/soviet-grocery-store/v3-reference-study/review')"],
 ["assets/environment_3d/soviet_grocery_store/soviet_grocery_store.asset.json", "output/soviet-grocery-store/v3-reference-study/model-r3/soviet_grocery_store_v3.asset.json"],
 ['Abrir modelo Mercearia soviética.vbs','Revisar mercearia v3.vbs']
];
for(const [oldText,newText] of substitutions){
 if(suite.split(oldText).length!==2)throw Error('Lifecycle adapter anchor changed: '+oldText);
 suite=suite.replace(oldText,newText);
}
// Only the already-read, project-owned QA module and literal path constants are
// evaluated. No chat, remote page, manifest string or user input becomes code.
new Function('__dirname','require',suite)(__dirname,require);
