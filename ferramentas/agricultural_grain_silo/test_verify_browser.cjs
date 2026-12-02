const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net');
const {endpointSnapshot,freshEndpoint}=require('./verify_browser.cjs');

test('endpoint antigo com listener ativo permanece intacto e nao e aceito',async()=>{
 const dir=fs.mkdtempSync(path.join(process.env.TMPDIR||os.tmpdir(),'silo-endpoint-'));
 const file=path.join(dir,'DevToolsActivePort');
 const server=net.createServer();
 try{
  await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve)});
  const content=`${server.address().port}\n/devtools/browser/old\n`;
  fs.writeFileSync(file,content);
  const old=endpointSnapshot(file);
  assert.equal(freshEndpoint(file,old),null);
  assert.equal(fs.readFileSync(file,'utf8'),content);
  assert.equal(server.listening,true);
  fs.writeFileSync(file,`${server.address().port}\n/devtools/browser/new-identity\n`);
  assert.equal(freshEndpoint(file,old),server.address().port);
 }finally{await new Promise(resolve=>server.close(resolve));fs.rmSync(dir,{recursive:true,force:true})}
});

test('endpoint ausente ou incompleto e ignorado',()=>{
 const dir=fs.mkdtempSync(path.join(process.env.TMPDIR||os.tmpdir(),'silo-endpoint-'));
 const file=path.join(dir,'DevToolsActivePort');
 try{
  assert.equal(endpointSnapshot(file),null);
  assert.equal(freshEndpoint(file,null),null);
  for(const value of ['9222','0\n/devtools/browser/x','65536\n/devtools/browser/x','abc\n/devtools/browser/x','9222\n/devtools/page/x']){
   fs.writeFileSync(file,value);assert.equal(freshEndpoint(file,null),null,value);
  }
  fs.writeFileSync(file,'9222\r\n/devtools/browser/abc\r\n');
  assert.equal(freshEndpoint(file,null),9222);
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
});
