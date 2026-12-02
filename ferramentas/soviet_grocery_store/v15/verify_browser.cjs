/* Fixed owned local adapters; no remote/user strings are executable input. */
const fs=require('fs'),path=require('path');let source=fs.readFileSync(path.join(__dirname,'../v14/verify_browser.cjs'),'utf8');
for(const [a,b] of [['output/soviet-grocery-store/v14-no-conduit-lamp/review','output/soviet-grocery-store/v15-storefront/review'],['output/soviet-grocery-store/v14-no-conduit-lamp/candidate/soviet_grocery_store_v14.asset.json','output/soviet-grocery-store/v15-storefront/candidate-a/soviet_grocery_store_v15.asset.json'],['Revisar mercearia sem tubo e luminaria v14.vbs','Revisar mercearia vitrines v15.vbs']]){if(source.split(a).length!==2)throw Error('Viewer QA anchor drift '+a);source=source.replace(a,b)}
new Function('__dirname','require',source)(__dirname,require);
