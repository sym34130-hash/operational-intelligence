/* Adapter for the original V0.17 UI. Worker replacement is transactional. */
const OIFactu=(()=>{
 let active=null, candidate=null, serial=0, busy=false, state={phase:'idle',stage:'Importer le classeur Excel Lite',generation:null,error:null}, cacheNotice='';
 window.addEventListener('oi-session-end',()=>{active?.close();candidate?.close();active=null;candidate=null});
 function connection(){
  const worker=new Worker('/factu/worker.js');let jobs=new Map(),dead=false;
  function fail(reason){if(dead)return;dead=true;worker.terminate();for(const job of jobs.values()){clearTimeout(job.timer);job.reject(Error(reason))}jobs.clear()}
  worker.onerror=()=>fail('Moteur navigateur interrompu. Réimporter ou réessayer.');
  worker.onmessageerror=()=>fail('Réponse locale illisible');
  worker.onmessage=({data:m})=>{let job=jobs.get(m.id);if(!job)return;if(m.kind==='stage'){job.stage?.(m.data);return}jobs.delete(m.id);clearTimeout(job.timer);if(m.kind==='error')job.reject(Error(m.data));else job.resolve(m.data)};
  function call(kind,args={},transfer=[],stage=null){if(dead)return Promise.reject(Error('Moteur local arrêté'));let id=++serial;return new Promise((resolve,reject)=>{let timer=setTimeout(()=>fail('Délai de calcul local dépassé'),kind==='query'?120000:600000);jobs.set(id,{resolve,reject,stage,timer});try{worker.postMessage({id,kind,...args},transfer)}catch(e){clearTimeout(timer);jobs.delete(id);reject(e)}})}
  return {call,close:()=>fail('Moteur remplacé'),get dead(){return dead}};
 }
 let identity='';
 function rejectFile(file,reason){
  const keep=active&&!active.dead;
  needsRecovery=true;
  document.body.classList.add('initial-loading','results-unavailable');
  document.body.classList.remove('results-loading','oi-present');
  const message=$('oi-refusal');
  message.textContent='Import refusé pour « '+file.name+' ». '+reason+(keep?' Base inchangée · '+identity:' Aucune base active.');
  message.hidden=false;
  $('oi-return').hidden=!keep;
  $('import-alert').hidden=true;
  message.focus();
 }
 function notice(text){cacheNotice=text;document.getElementById('oi-cache-status').textContent=(identity?'Base active · '+identity+' · ':'')+text;}
 function lock(v){busy=v;for(const id of ['reload','oi-clear','oi-file','oi-choose'])document.getElementById(id).disabled=v;document.getElementById('oi-drop').setAttribute('aria-busy',String(v));document.getElementById('oi-import-progress').hidden=!v;}
 async function load(file,restored=false){
  if(busy||!file)return;const old=active;lock(true);
  $('oi-refusal').hidden=true;$('oi-return').hidden=true;
  document.body.classList.add('initial-loading');state={phase:old?'reloading':'loading',stage:'Préparation du classeur',error:null,generation:state.generation};
  oiClearFocus();oiResetKoFocus();oiBriefTarget=null;reloading=true;needsRecovery=true;++seq;status('Calcul…');let alert=$('import-alert');alert.hidden=false;alert.textContent=state.stage+'…';$('oi-import-name').textContent=file.name;$('oi-import-stage').textContent=state.stage;
  try{
   await analysisTail;
   candidate=connection();const stage=s=>{state.stage=s;alert.textContent=s+'…';$('oi-import-stage').textContent=s;};
   // Runtime must be initialized successfully before the file is read or transferred.
   await candidate.call('init',{},[],stage);
   const buf=await file.arrayBuffer();const result=await candidate.call('import',{name:file.name,buffer:buf,loadedAt:restored?new Date(file.lastModified).toISOString():null},[buf],stage);
   if(!result.generation)throw Error('Import non confirmé');
   identity=file.name+' · '+result.raw.toLocaleString('fr-FR')+' lignes · Dernier enlèvement le '+result.last_pickup.split('-').reverse().join('/');
   active=candidate;candidate=null;old?.close();state={phase:'ready',stage:'Import terminé',generation:result.generation,error:null};
   $('oi-import-stage').textContent='Préparation du tableau de bord';if(restored)notice('BDD restaurée depuis cette session.');
   else{
    try{await OISessionCache.save('factu',file);notice('BDD conservée après F5 dans cet onglet.');}
    catch(e){try{await OISessionCache.clear('factu')}catch{}notice('BDD active, mais conservation après F5 indisponible.');}
   }
   await recoverImport();document.body.classList.remove('initial-loading');page=1;
  }catch(e){candidate?.close();candidate=null;state={phase:'error',stage:'Import refusé',error:e.message,generation:old&&!old.dead?state.generation:null};if(active&&active.dead)active=null;
   if(restored){try{await OISessionCache.clear('factu')}catch{}notice('Restauration refusée : réimporter le classeur.');}
   const reason=/BadZipFile|not a zip|ZipError/i.test(e.message)?'Classeur illisible. Vérifiez le fichier XLSB dans Excel.':e.message.replace(/^.*?ValueError: /,'');
   if(active!==old&&active){
    active.close();active=null;identity='';notice('Affichage indisponible. Réimportez le classeur.');
    try{await OISessionCache.clear('factu')}catch{}
   }
   rejectFile(file,reason);
   return;
  }finally{reloading=false;lock(false)}
  if(active&&!active.dead&&!needsRecovery)await refresh();
 }
 async function request(path,opts={}){
  if(path==='/api/progress')return {...state};
  if(opts.method==='POST')throw transportError('Importer via Choisir une BDD.');
  if(!active||active.dead)throw transportError('Aucune BDD Factu disponible. Importer le classeur.');
  try{const [code,d]=await active.call('query',{path});if(code!==200){let e=transportError(d.error||'Calcul refusé');e.code=d.code;throw e;}return d;}
  catch(e){if(active?.dead){state.phase='error';state.error=e.message;state.generation=null;}throw e;}
 }
 async function start(){
  const panel=document.createElement('div');
  panel.innerHTML='<p id="oi-refusal" role="alert" tabindex="-1" hidden></p><button id="oi-return" type="button" hidden>Revenir à la base précédente</button>';
  $('oi-drop').before(panel);
  $('oi-refusal').style.cssText='color:#862b12;background:#fff2e8;border-left:4px solid #b54708;padding:14px;overflow-wrap:anywhere;line-height:1.55';
  $('oi-return').style.marginBottom='14px';
  $('oi-cache-status').style.cssText='overflow-wrap:anywhere;font-weight:600;line-height:1.5';
  $('oi-return').onclick=async()=>{
   if(busy||!active||active.dead)return;
   lock(true);reloading=true;state.phase='ready';state.error=null;
   try{await recoverImport();$('oi-refusal').hidden=true;$('oi-return').hidden=true;notice(cacheNotice);}
   catch(e){$('oi-refusal').textContent='Retour impossible. Réimportez le classeur.';return}
   finally{reloading=false;lock(false)}
   await refresh();
  };
  function pick(){if(!busy)$('oi-file').click()}function choose(f){if(!f||busy)return;if(!/\.xlsb$/i.test(f.name)){rejectFile(f,'Choisissez un fichier XLSB.');return}void load(f)}$('reload').onclick=pick;$('oi-choose').onclick=pick;$('oi-file').onchange=e=>{let f=e.target.files[0];e.target.value='';choose(f)};const drop=$('oi-drop');for(const event of ['dragenter','dragover'])drop.addEventListener(event,e=>{e.preventDefault();if(!busy)drop.classList.add('oi-drag')});for(const event of ['dragleave','drop'])drop.addEventListener(event,e=>{e.preventDefault();drop.classList.remove('oi-drag');if(event==='drop'&&!busy){const files=e.dataTransfer.files;if(files.length!==1){rejectFile({name:'sélection multiple'},'Déposez un seul classeur Excel.');return}choose(files[0])}});
  $('oi-clear').onclick=async()=>{if(busy)return;$('oi-session-menu').open=false;lock(true);try{await OISessionCache.clear('factu');active?.close();location.reload()}catch{notice('Effacement non confirmé. Fermer cet onglet.');lock(false)}};
  $('reload').textContent='Changer de fichier';$('source').textContent='Aucun classeur chargé';$('notice').textContent='Consultation locale · aucune donnée envoyée au serveur.';
  lock(true);try{const file=await OISessionCache.restore('factu');lock(false);if(file){await load(file,true);return}notice('Aucune BDD de session.');}catch{notice('Cache local indisponible. Importer le fichier.');}finally{lock(false)}
  $('import-alert').hidden=false;$('import-alert').textContent='Choisir le fichier Excel Lite enregistré (.xlsb).';
 }
 return {request,start};
})();
