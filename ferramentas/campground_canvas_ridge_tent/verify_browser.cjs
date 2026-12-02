/* Exercise the real canvas-tent launcher with the proven browser acceptance suite. */
const fs=require('fs'),path=require('path'),assert=require('assert'),Module=require('module');
let source=fs.readFileSync(path.resolve(__dirname,'../rural_watermill/verify_browser.cjs'),'utf8').replace(/\r\n/g,'\n');
for(const [oldValue,newValue] of [
 ['output/rural-watermill','output/campground-canvas-ridge-tent/rev02'],
 ['tools.rural_watermill.review','tools.campground_canvas_ridge_tent.review'],
 ['assets/environment_3d/rural_watermill/moinho_rural.glb','assets/environment_3d/campground_canvas_ridge_tent/barraca_lona_cumeeira.glb'],
 ['Abrir modelo Moinho rural.vbs','Abrir modelo Barraca de lona.vbs'],
 ["includes('rural_watermill')","includes('campground_canvas_ridge_tent')"],
 ["model:'rural-watermill'","model:'campground-canvas-ridge-tent'"]]){
 assert.equal(source.split(oldValue).length-1,1,'Acceptance contract changed: '+oldValue);source=source.replace(oldValue,newValue);
}
assert(!source.includes('rural_watermill')&&!source.includes('rural-watermill'),'Old acceptance target remains');
const adapted=new Module(__filename,module);adapted.filename=__filename;adapted.paths=module.paths;adapted._compile(source,__filename);