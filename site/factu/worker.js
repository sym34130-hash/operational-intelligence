/* No workbook bytes cross the network. All input, ZIP decoding and calculations occur in this worker. */
'use strict';
let runtime=null, importFn=null, queryFn=null, bootPromise=null;
const send=(id,kind,data)=>postMessage({id,kind,data});
async function boot(id){
 if(!bootPromise)bootPromise=(async()=>{
  send(id,'stage','Chargement du moteur Python local');
  importScripts('/runtime/pyodide.js');
  runtime=await loadPyodide({indexURL:new URL('/runtime/',self.location.origin).href,stdout:()=>{},stderr:()=>{}});
  await Promise.all(['factu_import.py','factu_views.py','browser_engine.py'].map(async name=>{
   const response=await fetch('/factu/'+name,{credentials:'same-origin',cache:'no-store'});
   if(!response.ok)throw Error('Moteur indisponible');
   runtime.FS.writeFile('/'+name,await response.text());
  }));
  runtime.runPython('import sys\nsys.path.insert(0,"/")\nfrom browser_engine import import_local, query_local\nimport hashlib, zlib, struct, zipfile, uuid\nassert hashlib.sha256(b"test").hexdigest() == "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"');
  importFn=runtime.globals.get('import_local');queryFn=runtime.globals.get('query_local');
  runtime.FS.mkdir('/input');
 })();
 return bootPromise;
}
let chain=Promise.resolve();
self.onmessage=({data:m})=>{chain=chain.then(async()=>{
 const id=m.id;
 try{
  if(m.kind==='init'){await boot(id);return send(id,'result',true)}
  await boot(id);
  if(m.kind==='import'){
   if(typeof m.name!=='string'||!/\.xlsb$/i.test(m.name)||m.name.includes('/')||m.name.includes('\\')||m.name.includes('\0'))throw Error('Nom XLSB invalide');
   const path='/input/'+m.name;
   try{
    runtime.FS.writeFile(path,new Uint8Array(m.buffer));
    m.buffer=null;
    send(id,'stage','Lecture du classeur dans le navigateur');
    const result=importFn(path,m.loadedAt||null,stage=>send(id,'stage',String(stage)));
    send(id,'result',JSON.parse(result));
   }finally{try{runtime.FS.unlink(path)}catch{}}
  }else if(m.kind==='query')send(id,'result',JSON.parse(queryFn(m.path)));
  else throw Error('Commande inconnue');
 }catch(e){let text=String(e?.message||e);const lines=text.trim().split('\n');send(id,'error',lines.at(-1)?.slice(0,250)||'Calcul local indisponible');}
}).catch(()=>{});};
