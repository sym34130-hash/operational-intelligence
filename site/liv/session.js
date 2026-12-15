/* Liv is read-only. Independent encrypted tab cache; no upload endpoint. */
'use strict';
(()=>{
 const $=id=>document.getElementById(id), configHash='e5a2db4acb721e6c12e872047e1d20a8c9b55b497ef7b943f43562d6f2801c95';
 let active=null, controller=null, worker=null, config=null,busy=false,serial=0;
 const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
 const status=s=>{$('livStatus').textContent=s;};
 function lock(v){busy=v;for(const id of ['livFile','livConfig','livLoad','livClear','livCancel'])$(id).disabled=v;$('livImport').setAttribute('aria-busy',String(v));}
 function showImport(){if(busy)return;$('livNotice').textContent='';$('livHost').hidden=true;$('livImport').hidden=false;$('livCancel').hidden=!active;$('livConfigStatus').textContent=config?'Référentiel privé validé pour cette session.':'Référentiel des regroupements validés : à sélectionner lors du premier import.';status('');$('livFile').focus();}
 function showDashboard(){ $('livImport').hidden=true;$('livHost').hidden=false; }
 function renderData(p){
  controller?.abort();controller=new AbortController();document.body.classList.remove('presenting','rail-compact','scope-in-view');delete window.__livTest;
  $('livHost').replaceChildren($('livShell').content.cloneNode(true));showDashboard();
  window.mountLiv(p,controller.signal);
  if(!window.__livTest||$('content').querySelector('.error'))throw Error('Restitution locale invalide');
  $('livReopen').onclick=showImport;window.scrollTo(0,0);
 }
 function call(w,kind,args={},transfer=[]){let id=++serial;return new Promise((resolve,reject)=>{
  const clean=()=>{clearTimeout(timer);w.removeEventListener('message',on);w.removeEventListener('error',err);w.removeEventListener('messageerror',err);};
  const on=({data:m})=>{if(m.id!==id)return;if(m.kind==='stage'){status(m.data+'…');return}clean();m.kind==='error'?reject(Error(m.data)):resolve(m.data);};
  const err=()=>{clean();reject(Error('Moteur navigateur interrompu'))};const timer=setTimeout(()=>{clean();reject(Error('Délai de calcul local dépassé'))},600000);
  w.addEventListener('message',on);w.addEventListener('error',err);w.addEventListener('messageerror',err);try{w.postMessage({id,kind,...args},transfer)}catch(e){clean();reject(e)}
 });}
 async function bundle(file,cfg){const prefix=new Uint8Array(8),dv=new DataView(prefix.buffer);dv.setUint32(0,0x4c495631);dv.setUint32(4,cfg.byteLength);return new File([prefix,cfg,file],file.name,{type:'application/octet-stream'});}
 async function unbundle(f){const prefix=new DataView(await f.slice(0,8).arrayBuffer());if(prefix.byteLength!==8||prefix.getUint32(0)!==0x4c495631)throw Error('Session Liv invalide');let n=prefix.getUint32(4);if(n===0||n>f.size-8)throw Error('Session Liv incomplète');return {file:new File([f.slice(8+n)],f.name),cfg:await f.slice(8,8+n).arrayBuffer()};}
 async function load(file,cfg,restored=false){
  if(busy)return;lock(true);const old=active;const t=performance.now();
  try{if(!file||!/\.xlsb$/i.test(file.name))throw Error('Choisir un classeur XLSB enregistré.');if(!cfg)throw Error('Sélectionner le référentiel privé Liv validé.');
   status('Vérification locale du fichier…');if(await hash(cfg)!==configHash)throw Error('Référentiel privé Liv non reconnu.');
   const buf=await file.arrayBuffer(),identity=await hash(buf);if(old&&old.hash===identity){config=cfg;showDashboard();$('livNotice').textContent='Classeur identique : résultat validé conservé.';window.__livImportMetrics={calculationMs:0,totalMs:performance.now()-t,restored:false,reused:true};return;}
   worker=new Worker('/liv/worker.js');await call(worker,'init');let result=await call(worker,'import',{buffer:buf,config:cfg.slice(0)},[buf]);const p=JSON.parse(result.payload);
   if(p.hash!==identity||p.mode!=='2f'||p.checks!==5||!Array.isArray(p.rows)||!p.rows.length)throw Error('Import non confirmé');
   try{renderData(p)}catch(e){if(old)renderData(old.payload);else{$('livHost').replaceChildren();$('livHost').hidden=true;$('livImport').hidden=false}throw e;}
   active={hash:identity,payload:p};config=cfg;
   if(!restored){try{await OISessionCache.save('liv',await bundle(file,cfg));$('livNotice').textContent='Classeur validé · session conservée après F5.';}catch{try{await OISessionCache.clear('liv')}catch{}$('livNotice').textContent='Classeur validé · restauration après F5 indisponible.';}}
   else $('livNotice').textContent='Classeur validé · session restaurée.';
   window.__livImportMetrics={calculationMs:result.calculationMs,totalMs:performance.now()-t,restored};
  }catch(e){if(old){active=old;showDashboard();$('livNotice').textContent='Import refusé — dernier résultat valide conservé. '+e.message;}else{status('Import refusé : '+e.message);if(restored){try{await OISessionCache.clear('liv')}catch{}}}}
  finally{worker?.terminate();worker=null;lock(false);$('livFile').value='';$('livConfig').value='';}
 }
 $('livLoad').onclick=async()=>{if(busy)return;let file=$('livFile').files[0],cf=$('livConfig').files[0];lock(true);try{const cfg=cf?await cf.arrayBuffer():config;lock(false);await load(file,cfg)}catch(e){status(e.message);lock(false)}};
 $('livCancel').onclick=()=>{if(active)showDashboard()};
 $('livClear').onclick=async()=>{if(busy)return;lock(true);try{await OISessionCache.clear('liv');active=null;config=null;controller?.abort();$('livHost').replaceChildren();location.reload()}catch{status('Effacement non confirmé. Fermer cet onglet.');lock(false)}};
 window.addEventListener('pagehide',()=>worker?.terminate());
 (async()=>{lock(true);try{const f=await OISessionCache.restore('liv');lock(false);if(f){const {file,cfg}=await unbundle(f);await load(file,cfg,true);}}catch{try{await OISessionCache.clear('liv')}catch{}status('Session non restaurée. Importer le classeur.')}finally{lock(false)}})();
})();
