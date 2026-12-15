/* Adapter for the original V0.17 UI. Worker replacement is transactional. */
const OIFactu=(()=>{
 let active=null, candidate=null, serial=0, busy=false, state={phase:'idle',stage:'Importer le classeur Excel Lite',generation:null,error:null}, cacheNotice='';
 function connection(){
  const worker=new Worker('/factu/worker.js');let jobs=new Map(),dead=false;
  function fail(reason){if(dead)return;dead=true;worker.terminate();for(const job of jobs.values()){clearTimeout(job.timer);job.reject(Error(reason))}jobs.clear()}
  worker.onerror=()=>fail('Moteur navigateur interrompu. Réimporter ou réessayer.');
  worker.onmessageerror=()=>fail('Réponse locale illisible');
  worker.onmessage=({data:m})=>{let job=jobs.get(m.id);if(!job)return;if(m.kind==='stage'){job.stage?.(m.data);return}jobs.delete(m.id);clearTimeout(job.timer);if(m.kind==='error')job.reject(Error(m.data));else job.resolve(m.data)};
  function call(kind,args={},transfer=[],stage=null){if(dead)return Promise.reject(Error('Moteur local arrêté'));let id=++serial;return new Promise((resolve,reject)=>{let timer=setTimeout(()=>fail('Délai de calcul local dépassé'),kind==='query'?120000:600000);jobs.set(id,{resolve,reject,stage,timer});try{worker.postMessage({id,kind,...args},transfer)}catch(e){clearTimeout(timer);jobs.delete(id);reject(e)}})}
  return {call,close:()=>fail('Moteur remplacé'),get dead(){return dead}};
 }
 function notice(text){cacheNotice=text;document.getElementById('oi-cache-status').textContent=text;}
 function lock(v){busy=v;document.getElementById('reload').disabled=v;document.getElementById('oi-clear').disabled=v;document.getElementById('oi-file').disabled=v;}
 async function load(file,restored=false){
  if(busy||!file)return;const old=active;lock(true);state={phase:old?'reloading':'loading',stage:'Préparation du classeur',error:null,generation:state.generation};
  reloading=true;needsRecovery=true;++seq;status('Calcul…');let alert=$('import-alert');alert.hidden=false;alert.textContent=state.stage+'…';
  try{
   await analysisTail;
   candidate=connection();const stage=s=>{state.stage=s;alert.textContent=s+'…';};
   // Runtime must be initialized successfully before the file is read or transferred.
   await candidate.call('init',{},[],stage);
   const buf=await file.arrayBuffer();const result=await candidate.call('import',{name:file.name,buffer:buf,loadedAt:restored?new Date(file.lastModified).toISOString():null},[buf],stage);
   if(!result.generation)throw Error('Import non confirmé');
   active=candidate;candidate=null;old?.close();state={phase:'ready',stage:'Import terminé',generation:result.generation,error:null};
   if(restored)notice('BDD restaurée depuis cette session.');
   else{
    try{await OISessionCache.save('factu',file);notice('BDD conservée après F5 dans cet onglet.');}
    catch(e){try{await OISessionCache.clear('factu')}catch{}notice('BDD active, mais conservation après F5 indisponible.');}
   }
   await recoverImport();document.body.classList.remove('initial-loading');page=1;
  }catch(e){candidate?.close();candidate=null;state={phase:'error',stage:'Import refusé',error:e.message,generation:old&&!old.dead?state.generation:null};if(active&&active.dead)active=null;
   if(restored){try{await OISessionCache.clear('factu')}catch{}notice('Restauration refusée : réimporter le classeur.');}
   if(active&&!active.dead){try{await recoverImport();alert.hidden=false;alert.textContent='Import refusé — dernière BDD valide conservée. '+e.message;}catch{status('Calcul non disponible. Réimporter.',true);}}
   else{needsRecovery=true;alert.hidden=false;alert.textContent='Import non confirmé : '+e.message;status('Import non confirmé. Choisir un classeur XLSB.',true);}
  }finally{reloading=false;lock(false)}
  if(active&&!active.dead&&!needsRecovery){await refresh();if(state.phase==='error'){alert.hidden=false;alert.textContent='Import refusé — dernière BDD valide conservée. '+state.error;}}
 }
 async function request(path,opts={}){
  if(path==='/api/progress')return {...state};
  if(opts.method==='POST')throw transportError('Importer via Choisir une BDD.');
  if(!active||active.dead)throw transportError('Aucune BDD Factu disponible. Importer le classeur.');
  try{const [code,d]=await active.call('query',{path});if(code!==200){let e=transportError(d.error||'Calcul refusé');e.code=d.code;throw e;}return d;}
  catch(e){if(active?.dead){state.phase='error';state.error=e.message;state.generation=null;}throw e;}
 }
 async function start(){
  $('reload').onclick=()=>$('oi-file').click();$('oi-file').onchange=e=>{let f=e.target.files[0];e.target.value='';if(f)void load(f)};
  $('oi-clear').onclick=async()=>{if(busy)return;lock(true);try{await OISessionCache.clear('factu');active?.close();location.reload()}catch{notice('Effacement non confirmé. Fermer cet onglet.');lock(false)}};
  $('reload').textContent='Importer une BDD';$('source').textContent='Aucun classeur chargé';$('notice').textContent='Consultation locale · aucune donnée envoyée au serveur.';
  lock(true);try{const file=await OISessionCache.restore('factu');lock(false);if(file){await load(file,true);return}notice('Aucune BDD de session.');}catch{notice('Cache local indisponible. Importer le fichier.');}finally{lock(false)}
  $('import-alert').hidden=false;$('import-alert').textContent='Choisir le fichier Excel Lite enregistré (.xlsb).';
 }
 return {request,start};
})();
