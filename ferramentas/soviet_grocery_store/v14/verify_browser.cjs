/* Fixed local QA adapters only: no user/remote strings become code. */
const fs=require('fs'),path=require('path');let source=fs.readFileSync(path.join(__dirname,'../v13/verify_browser.cjs'),'utf8');
for(const [a,b] of [['output/soviet-grocery-store/v13-exterior-finish/review-b','output/soviet-grocery-store/v14-no-conduit-lamp/review'],['output/soviet-grocery-store/v13-exterior-finish/candidate-b/soviet_grocery_store_v13.asset.json','output/soviet-grocery-store/v14-no-conduit-lamp/candidate/soviet_grocery_store_v14.asset.json'],['Revisar mercearia acabamento externo v13.vbs','Revisar mercearia sem tubo e luminaria v14.vbs']]){if(source.split(a).length!==2)throw Error('Anchor drift '+a);source=source.replace(a,b)}
// Windows may briefly lock DevToolsActivePort while Edge publishes it. Retry
// only those transient reads, keeping the same original finite wait deadline.
const localFs=Object.create(fs);localFs.readFileSync=function(file,...args){
 let text=fs.readFileSync(file,...args);
 if(path.resolve(String(file))===path.resolve(__dirname,'../verify_browser.cjs')){
  const a="const p=fs.readFileSync(endpoint,'utf8').trim().split(/\\r?\\n/)[0];";
  const b="let p;try{p=fs.readFileSync(endpoint,'utf8').trim().split(/\\r?\\n/)[0]}catch(error){if(['EBUSY','ENOENT','EACCES'].includes(error.code))return false;throw error;}";
  if(typeof text!=='string'||text.split(a).length!==2)throw Error('Endpoint observer anchor drift');text=text.replace(a,b);
 }
 return text;
};
const localRequire=name=>name==='fs'?localFs:require(name);
new Function('__dirname','require',source)(__dirname,localRequire);
