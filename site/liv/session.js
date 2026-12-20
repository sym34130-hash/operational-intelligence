/* Liv is read-only. Independent encrypted tab cache; no upload endpoint. */
'use strict';
(()=>{
 const $=id=>document.getElementById(id);
 let active=null, controller=null, worker=null,busy=false,serial=0;
 window.addEventListener('oi-session-end',()=>{controller?.abort();worker?.terminate();active=null});
 const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
 const status=s=>{$('livStatus').textContent=s;$('livStage').textContent=s;};
 function lock(v){busy=v;for(const id of ['livFile','livLoad','livClear','livCancel'])$(id).disabled=v;$('livImport').setAttribute('aria-busy',String(v));$('livProgress').hidden=!v;}
 function identify(a){
  return a.name+' · '+a.payload.sourceRows.toLocaleString('fr-FR')+' lignes · Calcul Excel le '+a.payload.date.replace('T',' à ');
 }
 function banner(label){
  $('livNotice').textContent=label+' · '+identify(active);
 }
 function showImport(){if(busy)return;$('livNotice').textContent='';$('livHost').hidden=true;$('livImport').hidden=false;$('livCancel').hidden=!active;status(active?'Base actuelle · '+identify(active):'');$('livLoad').focus();}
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
 // New cache stores only the XLSB. Older encrypted bundles remain readable.
 async function unbundle(f){const b=await f.slice(0,8).arrayBuffer();if(b.byteLength!==8)throw Error('Session Liv invalide');const prefix=new DataView(b);if(prefix.getUint32(0)!==0x4c495631)return f;let n=prefix.getUint32(4);if(n>f.size-8)throw Error('Session Liv incomplète');return new File([f.slice(8+n)],f.name,{type:'application/octet-stream'});}
 async function load(file,restored=false){
  if(busy)return;lock(true);const old=active;$('livCancel').hidden=!old;const t=performance.now();
  try{if(!file||!/\.xlsb$/i.test(file.name))throw Error('Choisir un classeur XLSB enregistré.');$('livName').textContent=file.name;
   status('Vérification locale du fichier…');
   const buf=await file.arrayBuffer(),identity=await hash(buf);if(old&&old.hash===identity){showDashboard();banner('Contenu identique au classeur actif');window.__livImportMetrics={calculationMs:0,totalMs:performance.now()-t,restored:false,reused:true};return;}
   worker=new Worker('/liv/worker.js');await call(worker,'init');let result=await call(worker,'import',{buffer:buf},[buf]);worker.terminate();worker=null;
   const p=JSON.parse(result.payload);result.payload=null;
   if(p.hash!==identity||p.mode!=='2f'||p.checks!==5||!Array.isArray(p.rows)||!p.rows.length)throw Error('Import non confirmé');
   try{renderData(p)}catch(e){if(old)renderData(old.payload);else{$('livHost').replaceChildren();$('livHost').hidden=true;$('livImport').hidden=false}throw e;}
   active={hash:identity,payload:p,name:file.name};
   if(!restored){try{await OISessionCache.save('liv',file);banner('Classeur validé · session conservée après F5');}catch{try{await OISessionCache.clear('liv')}catch{}banner('Classeur actif · réimport nécessaire après F5');}}
   else banner('Session restaurée');
   window.__livImportMetrics={calculationMs:result.calculationMs,totalMs:performance.now()-t,restored};
  }catch(e){if(old){
    active=old;
    $('livHost').hidden=true;$('livImport').hidden=false;$('livCancel').hidden=false;
    status('Import refusé pour '+file.name+' — '+e.message+' · Base inchangée · '+identify(old)+'. Réessayez ou revenez au tableau de bord.');
   }else{status('Import refusé : '+e.message);if(restored){try{await OISessionCache.clear('liv')}catch{}}}}
  finally{worker?.terminate();worker=null;lock(false);$('livFile').value='';}
 }
 function choose(file){if(busy||!file)return;if(!/\.xlsb$/i.test(file.name)){status('Choisissez un classeur Excel au format XLSB (.xlsb).');return;}void load(file);}
 $('livLoad').onclick=()=>{if(!busy)$('livFile').click()};$('livFile').onchange=e=>{const f=e.target.files[0];e.target.value='';choose(f)};
 const drop=$('livDrop');for(const event of ['dragenter','dragover'])drop.addEventListener(event,e=>{e.preventDefault();if(!busy)drop.classList.add('oi-drag')});for(const event of ['dragleave','drop'])drop.addEventListener(event,e=>{e.preventDefault();drop.classList.remove('oi-drag');if(event==='drop'&&!busy){const files=e.dataTransfer.files;if(files.length!==1){status('Déposez un seul classeur Excel.');return}choose(files[0]);}});
 $('livCancel').onclick=()=>{if(active){showDashboard();banner('Base active')}};
 $('livClear').onclick=async()=>{if(busy)return;lock(true);try{await OISessionCache.clear('liv');active=null;controller?.abort();$('livHost').replaceChildren();location.reload()}catch{status('Effacement non confirmé. Fermer cet onglet.');lock(false)}};
 window.addEventListener('pagehide',()=>worker?.terminate());
 (async()=>{lock(true);try{const f=await OISessionCache.restore('liv');lock(false);if(f){const file=await unbundle(f);await load(file,true);}}catch{try{await OISessionCache.clear('liv')}catch{}status('Session non restaurée. Importer le classeur.')}finally{lock(false)}})();
})();
