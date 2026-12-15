/* All workbook bytes and the confidential grouping dictionary stay in this browser worker. */
'use strict';
let runtime=null, bootPromise=null, calculate=null;
const modules=['site2f.py','raw_rules.py','qualifications.py','fast_sparse.py','structural.py','source_headers.json','pyxlsb/__init__.py','pyxlsb/biff12.py','pyxlsb/handlers.py','pyxlsb/reader.py','pyxlsb/stringtable.py','pyxlsb/workbook.py','pyxlsb/worksheet.py'];
const send=(id,kind,data)=>postMessage({id,kind,data});
async function boot(id){
 if(!bootPromise)bootPromise=(async()=>{
  send(id,'stage','Chargement du moteur local');
  importScripts('/runtime/pyodide.js');
  runtime=await loadPyodide({indexURL:new URL('/runtime/',self.location.origin).href,stdout:()=>{},stderr:()=>{}});
  runtime.FS.mkdir('/liv_engine');runtime.FS.mkdir('/liv_engine/pyxlsb');
  for(const name of modules){const r=await fetch('/liv/'+name,{credentials:'same-origin',cache:'no-store'});if(!r.ok)throw Error('Moteur Liv indisponible');runtime.FS.writeFile('/liv_engine/'+name,new Uint8Array(await r.arrayBuffer()));}
  runtime.runPython('import sys, json, hashlib, zipfile, struct, tempfile\nsys.path.insert(0,"/liv_engine")\nfrom site2f import calculate_candidate\ndef import_liv():\n    with open("/liv_config.json","rb") as f: cfg=f.read()\n    return json.dumps(calculate_candidate("/liv_input.xlsb",cfg),ensure_ascii=True,separators=(",",":"))');
  calculate=runtime.globals.get('import_liv');
 })();return bootPromise;
}
let chain=Promise.resolve();self.onmessage=({data:m})=>{chain=chain.then(async()=>{
 try{await boot(m.id);if(m.kind==='init')return send(m.id,'result',true);
  if(m.kind!=='import'||!(m.buffer instanceof ArrayBuffer)||!(m.config instanceof ArrayBuffer))throw Error('Import local invalide');
  try{runtime.FS.writeFile('/liv_input.xlsb',new Uint8Array(m.buffer));runtime.FS.writeFile('/liv_config.json',new Uint8Array(m.config));m.buffer=null;m.config=null;send(m.id,'stage','Lecture et contrôle des registres Excel');const t=performance.now(),payload=calculate();send(m.id,'result',{payload,calculationMs:performance.now()-t});}
  finally{for(const p of ['/liv_input.xlsb','/liv_config.json']){try{runtime.FS.unlink(p)}catch{}}}
 }catch(e){const line=String(e?.message||e).trim().split('\n').at(-1);send(m.id,'error',(line||'Import local refusé').slice(0,350));}
}).catch(()=>{});};
