'use strict';
// The server validates the session, never receives workbook bytes or local keys.
const OISessionCache=(()=>{
 const dbName='oi-session-cache-v1', prefix='oi-session-v1:', modules=['factu','liv','driver'];
 const root=document.documentElement;
 const gate=document.createElement('style');
 gate.textContent='html[data-oi-locked] body,html[data-oi-locked] body *{visibility:hidden!important}html[data-oi-locked]::before{content:attr(data-oi-locked);display:block;position:fixed;inset:0;z-index:2147483647;padding:15vh 8vw;background:#102d40;color:white;font:600 16px/1.6 system-ui;text-align:center}';
 document.head.append(gate);
 let scope='',until=0,timer,heartbeat,checking,closed=false,suspended=false,manual=false,channel;
 let accept;
 const ready=new Promise(resolve=>{accept=resolve});
 const lock=(text='Vérification de la session…')=>{
  root.setAttribute('data-oi-locked',text);
  document.body.inert=true;
 };
 function reveal(){
  if(!closed&&!suspended&&!document.hidden&&until>Date.now()){
   root.removeAttribute('data-oi-locked');
   document.body.inert=false;
  }
 }
 const random=n=>Array.from(crypto.getRandomValues(new Uint8Array(n)),x=>x.toString(16).padStart(2,'0')).join('');
 function open(){
  return new Promise((resolve,reject)=>{
   const r=indexedDB.open(dbName,1);
   r.onupgradeneeded=()=>r.result.createObjectStore('files');
   r.onsuccess=()=>{r.result.onversionchange=()=>r.result.close();resolve(r.result)};
   r.onerror=()=>reject(r.error);
   r.onblocked=()=>reject(Error('Cache local bloqué'));
  });
 }
 async function transaction(mode,work){
  const db=await open();
  try{
   return await new Promise((resolve,reject)=>{
    const tx=db.transaction('files',mode), store=tx.objectStore('files');
    const req=work(store);
    tx.oncomplete=()=>resolve(req?.result);
    tx.onabort=()=>reject(tx.error||Error('Transaction annulée'));
    tx.onerror=()=>reject(tx.error||Error('Cache indisponible'));
   });
  }finally{db.close()}
 }
 function dropDatabase(){
  return new Promise((resolve,reject)=>{
   const r=indexedDB.deleteDatabase(dbName);
   r.onsuccess=resolve;
   r.onerror=()=>reject(r.error);
   r.onblocked=()=>reject(Error('Cache occupé'));
  });
 }
 // New sessions cannot restore a previous session, including pre-RC33 copies.
 async function sweep(){
  if(indexedDB.databases&&!(await indexedDB.databases()).some(d=>d.name===dbName))return;
  await transaction('readwrite',s=>{
   const r=s.openKeyCursor();
   r.onsuccess=()=>{
    const c=r.result;if(!c)return;
    const [context,expires]=String(c.key).split(':');
    // Driver owns legacy records during the active login. Login and logout clear them.
    if(context==='driver'){c.continue();return}
    if(context!==scope||!(Number(expires)>Date.now()))s.delete(c.key);
    else collectLater(c.key);
    c.continue();
   };
  });
 }
 function forget(){
  for(const name of modules)try{sessionStorage.removeItem(prefix+name)}catch{}
 }
 function current(name){
  const raw=sessionStorage.getItem(prefix+name);
  if(!raw)return null;
  try{
   const {id,key}=JSON.parse(raw);
   const fields=id.split(':');
   if(fields.length===4&&fields[0]===scope&&Number(fields[1])>Date.now()&&fields[2]===name&&
      /^[a-f0-9]{32}$/.test(fields[3])&&/^[a-f0-9]{64}$/.test(key))return {id,key};
  }catch{}
  sessionStorage.removeItem(prefix+name);
  return null;
 }
 // Each import is immutable. A duplicate tab inherits a copy of sessionStorage.
 // Claim the slot for this document, or give the duplicate an independent copy.
 const owners=new Map();
 // Keep live slots reserved across a switch to the portal or the other module.
 // Peers may collect abandoned slots only after allowing a reload to take the lock.
 function collectLater(id){
  if(!navigator.locks||typeof id!=='string'||!id.startsWith(scope+':'))return;
  setTimeout(()=>{
   if(!valid()||owners.has(id)||suspended)return;
   navigator.locks.request('oi-file:'+id,{ifAvailable:true},async grant=>{
    if(!grant||!valid())return;
    if(indexedDB.databases&&!(await indexedDB.databases()).some(d=>d.name===dbName))return;
    await transaction('readwrite',s=>s.delete(id));
   }).catch(()=>{});
  },30000);
 }
 function holdOtherSlots(){
  for(const name of modules)try{
   if(name==='driver')continue;
   const slot=current(name);
   if(slot&&location.pathname!=='/'+name+'/')claim(slot.id).catch(()=>{});
  }catch{}
 }
 function claim(id){
  if(owners.has(id))return Promise.resolve(true);
  if(!navigator.locks)return Promise.resolve(!window.opener||performance.getEntriesByType('navigation')[0]?.type==='reload');
  return new Promise((resolve,reject)=>{
   navigator.locks.request('oi-file:'+id,{ifAvailable:true},grant=>{
    resolve(!!grant);
    if(grant)return new Promise(release=>owners.set(id,release));
   }).catch(reject);
  });
 }
 function release(id){owners.get(id)?.();owners.delete(id)}
 async function keyFor(hex){
  const bytes=new Uint8Array(hex.match(/../g).map(x=>parseInt(x,16)));
  return crypto.subtle.importKey('raw',bytes,'AES-GCM',false,['encrypt','decrypt']);
 }
 const valid=()=>!closed&&!manual&&scope&&Date.now()<until;
 function guard(){if(!valid())throw Error('Session non disponible')}
 async function save(name,file){
  await ready;guard();
  const old=current(name), key=random(32), id=[scope,until,name,random(16)].join(':');
  const label=new TextEncoder().encode(file.name),data=await file.arrayBuffer();
  const body=new Uint8Array(4+label.length+data.byteLength);
  new DataView(body.buffer).setUint32(0,label.length);
  body.set(label,4);body.set(new Uint8Array(data),4+label.length);
  const iv=crypto.getRandomValues(new Uint8Array(12));
  const encrypted=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:new TextEncoder().encode(id)},await keyFor(key),body);
  guard();
  if(navigator.locks&&!await claim(id))throw Error('Conflit de cache');
  try{
   await transaction('readwrite',s=>{
    guard();
    s.put({iv,encrypted,at:Date.now()},id);
    if(old)s.delete(old.id);
   });
   guard();
   sessionStorage.setItem(prefix+name,JSON.stringify({id,key}));
  }catch(e){
   release(id);
   if(!closed)await transaction('readwrite',s=>s.delete(id)).catch(()=>{});
   throw e;
  }finally{if(old)release(old.id)}
 }
 async function restore(name){
  await ready;guard();
  const slot=current(name);if(!slot)return null;
  const {id,key}=slot, own=await claim(id);
  if(!own)sessionStorage.removeItem(prefix+name);
  const record=await transaction('readonly',s=>s.get(id));
  if(!record){sessionStorage.removeItem(prefix+name);release(id);return null}
  const p=await crypto.subtle.decrypt({name:'AES-GCM',iv:record.iv,additionalData:new TextEncoder().encode(id)},await keyFor(key),record.encrypted);
  const n=new DataView(p).getUint32(0);
  if(n>p.byteLength-4)throw Error('Cache local invalide');
  guard();
  const file=new File([p.slice(4+n)],new TextDecoder().decode(p.slice(4,4+n)),{lastModified:record.at});
  if(!own)await save(name,file);
  return file;
 }
 async function clear(name){
  const slot=current(name);
  sessionStorage.removeItem(prefix+name);
  if(slot&&(!navigator.locks||await claim(slot.id))){
   try{await transaction('readwrite',s=>s.delete(slot.id))}
   finally{release(slot.id)}
  }
 }
 function broadcast(){
  try{localStorage.setItem('oi.logout',scope||'logout');localStorage.removeItem('oi.logout')}catch{}
  try{channel?.postMessage({kind:'logout',scope})}catch{}
 }
 async function leave({notify=false,replaced=false}={}){
  if(closed)return;
  closed=true;clearTimeout(timer);clearTimeout(heartbeat);
  lock('Session terminée. Retour à la connexion…');
  window.dispatchEvent(new Event('oi-session-end'));
  forget();for(const id of owners.keys())release(id);
  if(notify)broadcast();
  if(!replaced)await Promise.race([dropDatabase().catch(()=>{}),new Promise(r=>setTimeout(r,1500))]);
  location.replace('/login');
 }
 function expire(){return leave({notify:true})}
 async function validate(){
  if(closed||suspended||manual)return;
  if(checking)return checking;
  clearTimeout(heartbeat);
  checking=(async()=>{
   const started=Date.now(), controller=new AbortController();
   const timeout=setTimeout(()=>controller.abort(),12000);
   try{
    const r=await fetch('/api/session',{credentials:'same-origin',cache:'no-store',signal:controller.signal});
    if(closed||suspended||manual)return;
    if(r.status===401)return expire();
    if(!r.ok||r.redirected)throw Error('Session indisponible');
    const status=await r.json();
    if(closed||suspended||manual)return;
    if(!/^[a-f0-9]{32}$/.test(status.scope)||!Number.isFinite(status.remainingMs))throw Error('État de session invalide');
    if(scope&&scope!==status.scope)return leave({replaced:true});
    const first=!scope;
    scope=status.scope;
    until=started+status.remainingMs;
    if(until<=Date.now())return expire();
    clearTimeout(timer);
    timer=setTimeout(expire,until-Date.now());
    if(first){
     holdOtherSlots();
     sweep().catch(()=>{});
     accept();
    }
    reveal();
    heartbeat=setTimeout(()=>{if(!document.hidden)validate()},60000);
   }catch{
    if(closed||suspended||manual)return;
    lock('Connexion interrompue. Données masquées pendant la vérification. Nouvel essai automatique…');
    heartbeat=setTimeout(validate,5000);
   }finally{clearTimeout(timeout)}
  })().finally(()=>{checking=null});
  return checking;
 }
 function refresh(){
  if(closed||suspended||manual)return;
  lock();
  if(until&&Date.now()>=until)return expire();
  validate();
 }
 function notice(other){
  if(closed||manual)return;
  if(other==='logout'||!scope||!other||other===scope)leave();
 }
 try{
  channel=new BroadcastChannel('oi.logout');
  channel.onmessage=e=>{
   if(e.data==='logout'||e.data?.kind==='logout')notice(e.data?.scope);
   if(e.data?.kind==='release'&&scope)collectLater(e.data.id);
  };
 }catch{}
 addEventListener('storage',e=>{if(e.key==='oi.logout'&&e.newValue)notice(e.newValue)});
 addEventListener('offline',()=>{if(!closed){lock('Connexion interrompue. Données masquées.');clearTimeout(heartbeat);heartbeat=setTimeout(validate,5000)}});
 addEventListener('online',refresh);
 addEventListener('focus',refresh);
 document.addEventListener('visibilitychange',()=>{
  if(document.hidden)lock();else refresh();
 });
 addEventListener('pagehide',()=>{
  suspended=true;lock();
  for(const id of owners.keys()){
   try{channel?.postMessage({kind:'release',id})}catch{}
   release(id);
  }
 });
 addEventListener('pageshow',e=>{if(e.persisted)location.reload()});
 // A sleeping computer can delay the timer. Mask before handling any input on wake.
 for(const type of ['pointerdown','keydown','wheel'])addEventListener(type,e=>{
  if(until&&Date.now()>=until&&!manual){e.preventDefault();e.stopImmediatePropagation();expire()}
 },{capture:true,passive:false});
 async function logout(){
  manual=true;clearTimeout(heartbeat);
  const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),12000);
  try{
   const r=await fetch('/api/logout',{method:'POST',headers:{'X-OI-Request':'1'},signal:controller.signal});
   if(!r.ok&&r.status!==401)throw Error('Déconnexion non confirmée');
   closed=true;clearTimeout(timer);
   broadcast();
   forget();
   await dropDatabase();
  }catch(e){
   if(!closed){manual=false;broadcast();forget();await dropDatabase().catch(()=>{});validate()}
   throw e;
  }finally{clearTimeout(timeout)}
 }
 lock();validate();
 return {save,restore,clear,logout};
})();
