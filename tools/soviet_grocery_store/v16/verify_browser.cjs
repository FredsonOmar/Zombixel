/* Fixed locally inspected QA adapters only; no untrusted executable input. */
const fs=require('fs'),path=require('path');let source=fs.readFileSync(path.join(__dirname,'../v15/verify_browser.cjs'),'utf8');
for(const [a,b] of [['output/soviet-grocery-store/v15-storefront/review','output/soviet-grocery-store/v16-grilles/review'],['output/soviet-grocery-store/v15-storefront/candidate-a/soviet_grocery_store_v15.asset.json','output/soviet-grocery-store/v16-grilles/candidate-c/soviet_grocery_store_v16.asset.json'],['Revisar mercearia vitrines v15.vbs','Revisar mercearia grades v16.vbs']]){if(source.split(a).length!==2)throw Error('Grille QA anchor drift '+a);source=source.replace(a,b)}
new Function('__dirname','require',source)(__dirname,require);
