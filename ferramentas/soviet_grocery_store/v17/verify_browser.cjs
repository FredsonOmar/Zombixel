/* Only fixed locally owned project adapters execute, no user/page interpolation. */
const fs=require('fs'),path=require('path');let source=fs.readFileSync(path.join(__dirname,'../v15/verify_browser.cjs'),'utf8');
for(const [a,b] of [['output/soviet-grocery-store/v15-storefront/review','output/soviet-grocery-store/v17-concrete/review'],['output/soviet-grocery-store/v15-storefront/candidate-a/soviet_grocery_store_v15.asset.json','output/soviet-grocery-store/v17-concrete/candidate-c/soviet_grocery_store_v17.asset.json'],['Revisar mercearia vitrines v15.vbs','Revisar mercearia concreto v17.vbs']]){if(source.split(a).length!==2)throw Error('Concrete QA anchor drift '+a);source=source.replace(a,b)}
new Function('__dirname','require',source)(__dirname,require);
