/* Fixed local QA adapters only; no user/page content is executed. */
const fs=require('fs'),path=require('path');let source=fs.readFileSync(path.join(__dirname,'../v15/verify_browser.cjs'),'utf8');
for(const [a,b] of [['output/soviet-grocery-store/v15-storefront/review','output/soviet-grocery-store/v18-corner/review'],['output/soviet-grocery-store/v15-storefront/candidate-a/soviet_grocery_store_v15.asset.json','output/soviet-grocery-store/v18-corner/candidate-e/soviet_grocery_store_v18.asset.json'],['Revisar mercearia vitrines v15.vbs','Revisar mercearia quina v18.vbs']]){if(source.split(a).length!==2)throw Error('Corner QA anchor drift '+a);source=source.replace(a,b)}
new Function('__dirname','require',source)(__dirname,require);
