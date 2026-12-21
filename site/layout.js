/* Personal display order only. No workbook values, labels or identifiers are stored. */
(()=>{
'use strict';
if(window.oiLayoutLoaded)return;
window.oiLayoutLoaded=true;
const liv=location.pathname.startsWith('/liv/'),app=liv?'liv':'factu',prefix='oi.display.v1.'+app+'.';
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const css=document.createElement('style');css.textContent=`
body:not(.oi-present):not(.initial-loading) .oi-workspace-controls:has(#arrange){display:flex;float:none;clear:both}
body.initial-loading #arrange,body.presenting #arrange,body.oi-present #arrange{display:none!important}
#arrange{display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid #bdd1d7;background:#fff;color:#154759;border-radius:9px;padding:7px 11px;font-size:13px;font-weight:650;min-height:36px;cursor:pointer}
#arrange:hover,#arrange[data-personal]{background:#e2f5ef;color:#006457;border-color:#72b6a8}
#arrange:before{content:'';width:13px;height:13px;background:linear-gradient(currentColor 0 0) 0 0/5px 5px,linear-gradient(currentColor 0 0) 100% 0/5px 5px,linear-gradient(currentColor 0 0) 0 100%/5px 5px,linear-gradient(currentColor 0 0) 100% 100%/5px 5px;background-repeat:no-repeat}
#arrange-box{background:white;color:#163441;border:0;border-radius:20px;width:min(562px,95vw);max-width:95vw;max-height:90dvh;padding:0;box-shadow:0 20px 70px #041e3450;margin:auto;overflow:hidden;font:14px/1.45 system-ui;text-align:left}
#arrange-box[open]{display:flex;flex-direction:column}
#arrange-box::backdrop{background:#0b223997;backdrop-filter:blur(3px)}
#arrange-box *{box-sizing:border-box}
#arrange-box .ao-top{padding:20px 22px 14px;border-bottom:1px solid #dae5e7}
#arrange-box h2{color:#122e3e;font:700 21px/1.3 system-ui;margin:0 0 6px}
#arrange-box p{font-size:13px;margin:0;color:#476570}
#arrange-box .ao-body{padding:0 20px 18px;overflow:auto;overscroll-behavior:contain;background:#f4f8fa}
#arrange-box h3{margin:18px 0 6px;font-size:13px;font-weight:700;color:#325566}
#arrange-box .ao-row{display:flex;align-items:center;gap:4px;padding:5px 7px;border-radius:11px;background:white;border:1px solid #d5e1e6;margin:6px 0;min-height:50px}
#arrange-box .ao-grip{display:flex;align-items:center;gap:10px;flex:1;min-width:0;font-size:14px;font-weight:600;cursor:grab;touch-action:none;user-select:none;padding:6px 0;overflow-wrap:anywhere}
#arrange-box .ao-grip:before{content:'⠿';font-size:21px;color:#527981}
#arrange-box .ao-moving{background:#d6f4ec;border-color:#007968}
#arrange-box button{min-width:36px;min-height:36px;margin:0;padding:7px 10px;border:0;border-radius:9px;background:#eff5f7;color:#154759;font:600 13px system-ui;cursor:pointer;touch-action:manipulation}
#arrange-box .ao-row button{font-size:17px}
#arrange-box button:hover{background:#dcebef}
#arrange-box button:disabled{opacity:.32;cursor:default}
#arrange-box button:focus-visible,#arrange:focus-visible{outline:3px solid #168d88;outline-offset:1px}
#arrange-box .ao-foot{padding:13px 18px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;border-top:1px solid #dae5e7}
#arrange-box .ao-save{background:#006b61;color:white}
#arrange-box .ao-reset{margin-right:auto;background:transparent;text-decoration:underline}
#arrange-box .ao-info{width:100%;font-size:12px;color:#426471}
.ao-stack:not([hidden]){display:flex!important;align-items:stretch!important;flex-direction:column;min-width:0}.ao-stack>*{max-width:100%}
#cockpit.ao-custom>article.panel:not(#oi-linked){grid-column:auto!important}
.ao-custom>*{min-width:0}
@media(max-width:600px){#arrange-box .ao-body{padding:0 10px 12px}#arrange-box .ao-foot{padding:9px;gap:4px}#arrange-box .ao-top{padding:14px}#arrange-box .ao-grip{font-size:13px}#arrange-box .ao-reset{padding:5px}#arrange{font-size:12px;padding:6px 8px}}
/* When zoom or landscape leaves too little room for fixed header/footer,
   scroll the whole dialog so that all blocks and actions remain reachable. */
@media(max-height:460px){
 #arrange-box[open]{display:block;overflow-y:auto;overscroll-behavior:contain}
 #arrange-box .ao-body{overflow:visible}
 #arrange-box .ao-top{padding:8px 12px}
 #arrange-box h2{font-size:17px;margin-bottom:3px}
 #arrange-box h3{margin-top:0;padding-top:8px}
}
@media print{#arrange,#arrange-box{display:none!important}}
`;
document.head.append(css);
const box=document.createElement('dialog');box.id='arrange-box';box.setAttribute('aria-labelledby','arrange-title');box.setAttribute('aria-describedby','arrange-help');
box.innerHTML='<div class="ao-top"><h2 id="arrange-title"></h2><p id="arrange-help">Faites glisser les blocs dans chaque groupe ou utilisez les flèches. L’ordre se lit de gauche à droite, puis de haut en bas.</p></div><div class="ao-body" role="region" aria-label="Blocs à déplacer"></div><div class="ao-foot"><button class="ao-reset" type="button">Ordre par défaut</button><button class="ao-cancel" type="button">Annuler</button><button class="ao-save" type="button">Enregistrer</button><div class="ao-info" role="status" aria-atomic="true"></div></div>';
document.body.append(box);
const pane=box.querySelector('.ao-body'),info=box.querySelector('.ao-info');
const memory=new Map(),orig=new WeakMap(),registerDefaults=new WeakMap();
function read(k){
 if(memory.has(k))return memory.get(k);
 try{const x=JSON.parse(localStorage.getItem(k));if(x&&typeof x==='object'&&!Array.isArray(x))return x}catch{}
 return {};
}
function route(){
 const id=$(liv?'#nav [aria-current=page]':'.nav [aria-current=page]')?.dataset;
 const name=liv?id?.page:id?.view;
 if(!name)return '';
 return name+(['home','menu'].includes(name)&&$(liv?'#modeExec[aria-pressed=true]':'#oi-direction[aria-pressed=true]')?'-exec':'');
}
function clean(s){return (s||'').trim().replace(/\s+/g,' ').replace(/Agrandir$/,'').slice(0,75)}
function label(n,i){
 const title=n.querySelector(':scope > h2,:scope > h3,:scope > summary,:scope > .head h2,:scope > .bundle-title,:scope > .label,:scope > .muted');
 return clean(title?.textContent||n.querySelector('h2,h3,small,.label,summary')?.textContent||n.getAttribute('aria-label')||n.innerText.split('\n')[0])||'Bloc '+(i+1);
}
function groups(view){
 const result=[];
 function group(key,title,sel,match='*',names=[]){
  const host=$(sel);if(!host||!host.getClientRects().length)return;
  let nodes=[...host.children].filter(n=>n.matches(match)&&!n.hidden&&getComputedStyle(n).display!=='none');
  if(nodes.length<2)return;
  // Keep the original field identities across edits, including after a fresh render.
  if(key==='tools'){
   const initial=registerDefaults.get(host);
   if(initial&&initial.length===nodes.length&&nodes.every(n=>initial.includes(n)))nodes=initial;
   else registerDefaults.set(host,nodes);
  }
  const labels=nodes.map((n,i)=>names[i]||(n.matches('.diag-bundle,.oi-diagnostic-group')?label(n,i).replace(/^\d+\s*·?\s*/,''):label(n,i)));
  result.push({key:key+'-'+nodes.length,title,host,nodes,labels});
 }
 group('essentials','Mes priorités','#rc36','button',['OTIF final','Évolution','À qualifier','Premier motif','Agence']);
 if(liv){
  group('scores','Indicateurs','#content>.kpis, .cockpit-stage>.kpis,.net-overview>.kpis','.kpi');
  if(view==='home'){
   group('priority','Autres analyses','.liv-attention-grid','*',['Expéditeurs','Récurrence']);
   group('analysis','Principaux écarts','.ops-invest-grid','*',['Motifs des KO','Explorer les écarts']);
   group('follow','Suivi de la performance','.ops-follow-grid','*',['Évolution de l’OTIF','Ponctualité']);
   group('queue','Traitement','.queue','button',['À qualifier','Saisies non appliquées']);
  }
  if(view==='home-exec'){
   group('exec','Synthèse','.exec-grid','*',['OTIF final','Motifs des KO']);
   group('tasks','Traitement','.exec-queue','button',['KO après neutralisation','À qualifier','En attente']);
   group('bottom','Analyses','.exec-bottom');
   group('measures','Indicateurs','.exec-metrics');
  }
  if(view==='diag')group('analysis','Diagnostic','#diagAnalysis','.diag-bundle');
  if(view==='dist'||view==='history')group('main','Blocs de la page','#content',':not(.note)');
  if(view==='net'){
   group('net','Vue réseau','#content','*',['Bilan du réseau','Carte et agences','Investigation','Classement complet','Contexte de performance']);
   group('map','Carte et classement','.net-visual-grid','*',['Carte des origines','Agences du réseau hors Agen']);
   group('detail','Indicateurs de l’investigation','.net-focus-metrics');
  }
  if(view==='data')group('data','Source complète','#content .gridstats');
  if(view==='ko')group('tools','Filtres du registre','.reg-filters','label');
 }else{
  group('scores','Indicateurs','#kpis','.kpi');
  if(view.startsWith('menu')){
   group('main','Analyses du cockpit','#cockpit','article.panel:not(#oi-linked)');
   group('priority','Autres analyses','#priorityline .oi-brief-grid','*',['Expéditeurs','Récurrence']);
  }
  group('main','Blocs de la page','#detailgrid','.panel,.oi-diagnostic-group,#oi-structural');
  if(view==='diagnostic')all('#detailgrid .oi-diagnostic-group').forEach((n,i)=>group('family'+i,clean(n.querySelector('h2').textContent).replace(/^\d+/,''),'#detailgrid .oi-diagnostic-group:nth-of-type('+(i+1)+') .oi-diagnostic-inner','.panel'));
  if(view==='ko')group('tools','Filtres du registre','#kosection .actions','label',['Recherche','Qualification']);
  if(view==='data')group('data','Source complète','.oi-data-grid');
 }
 return result;
}
function sequence(g,saved){
 let list=saved[g.key];
 const def=g.nodes.map((_,i)=>i);
 // In RC35, the trend card preceded these two cards in one sortable group.
 if(g.key==='priority-2'&&!list&&Array.isArray(saved['priority-3'])){
  list=saved['priority-3'].filter(i=>i===1||i===2).map(i=>i-1);
 }
 return Array.isArray(list)&&list.length===def.length&&def.every(i=>list.includes(i))?list.slice():def;
}
let numbered=[],styled=[],activeKey='',draft,editor,drag,lastTouchDrop=-Infinity;
function restore(){
 for(const [text,old] of numbered)text.data=old;numbered=[];
 for(const host of styled){
  host.classList.remove('ao-custom','ao-stack');
  for(const n of host.children)if(orig.has(n)){
   const [val,priority]=orig.get(n);n.style.setProperty('order',val,priority);orig.delete(n);
  }
 }
 styled=[];
}
function apply(list,saved){
 restore();
 for(const g of list){
  const order=sequence(g,saved);
  if(g.key.startsWith('tools-')){
   // The register fields are contiguous and precede the fixed action buttons.
   // Real DOM order keeps Tab, Shift+Tab and assistive reading in visual order.
   // An unchanged order must make no DOM mutation (sync observes childList).
   const {host,nodes}=g;
   let anchor=[...host.children].find(n=>!nodes.includes(n))||null;
   for(let i=order.length-1;i>=0;i--){
    const node=nodes[order[i]];
    if(node.nextElementSibling!==anchor)host.insertBefore(node,anchor);
    anchor=node;
   }
   if(order.some((x,i)=>x!==i)){host.classList.add('ao-custom');styled.push(host)}
   continue;
  }
  if(order.every((x,i)=>x===i))continue;
  const children=[...g.host.children],slots=g.nodes.map(n=>children.indexOf(n));
  if(!/grid|flex/.test(getComputedStyle(g.host).display))g.host.classList.add('ao-stack');
  g.host.classList.add('ao-custom');styled.push(g.host);
  children.forEach((n,i)=>{
   const j=g.nodes.indexOf(n),pos=j<0?i:slots[order.indexOf(j)];
   const num=n.querySelector(':scope > .bundle-title,:scope > .oi-group-title > span')?.firstChild;
   if(num?.nodeType===3&&/^\d/.test(num.data)){numbered.push([num,num.data]);num.data=num.data.replace(/^\d+/,String(order.indexOf(j)+1))}
   orig.set(n,[n.style.order,n.style.getPropertyPriority('order')]);n.style.setProperty('order',String(pos),'important');
  });
 }
}
function sync(){
 const id=route(),bar=$(liv?'#workspaceBar .workspace-scope':'.oi-workspace-controls');
 if(!id||!bar)return;
 let btn=$('#arrange');
 if(!btn){btn=document.createElement('button');btn.id='arrange';btn.type='button';btn.textContent='Organiser';btn.setAttribute('aria-haspopup','dialog');btn.onclick=openEditor;bar.append(btn)}
 window.OIDaily?.sync(id,bar,liv);
 const key=prefix+id;
 if(box.open){if(activeKey===key)return;box.close()}
 activeKey=key;
 const saved=read(key);
 btn.disabled=document.body.classList.contains('results-loading');
 btn.toggleAttribute('data-personal',Object.keys(saved).length>0);
 if(id==='ko'||styled.length||Object.keys(saved).length)apply(groups(id),saved);
}
function openEditor(){
 if(document.body.classList.contains('results-loading'))return;
 const id=route();activeKey=prefix+id;
 editor=groups(id);draft={};
 for(const g of editor)draft[g.key]=sequence(g,read(activeKey));
 box.querySelector('h2').textContent='Organiser · '+clean($(liv?'#workspacePage':'#viewtitle').textContent);
 info.textContent=editor.length?'Disposition propre à cet onglet sur ce navigateur.':'Aucun bloc disponible. Attendez la fin du calcul.';
 draw();
 // Focaliser une commande nommée, même si la liste est défilante.
 const first=pane.querySelector('button:enabled')||box.querySelector('.ao-cancel');
 first.setAttribute('autofocus','');box.showModal();first.removeAttribute('autofocus');pane.scrollTop=0;box.scrollTop=0;
}
function move(g,from,to){
 const order=draft[g.key];
 if(to<0||to>=order.length||from===to)return;
 order.splice(to,0,order.splice(from,1)[0]);
 info.textContent=g.labels[order[to]]+' · position '+(to+1)+' sur '+order.length;
}
function draw(){
 pane.replaceChildren();
 for(const g of editor){
  const title=document.createElement('h3');title.id='arrange-group-'+g.key;title.textContent=g.title;pane.append(title);
  const stack=document.createElement('div');stack.setAttribute('role','group');stack.setAttribute('aria-labelledby',title.id);pane.append(stack);
  draft[g.key].forEach((id,i)=>{
   const r=document.createElement('div');r.className='ao-row';
   const handle=document.createElement('div');handle.className='ao-grip';handle.setAttribute('aria-hidden','true');handle.textContent=g.labels[id];r.append(handle);
   handle.onpointerdown=e=>{
    if(e.button!==0||drag)return;
    e.preventDefault();handle.setPointerCapture(e.pointerId);r.classList.add('ao-moving');
    drag={ptr:e.pointerId,from:i,to:i,y:e.clientY};
   };
   handle.onpointermove=e=>{
    if(drag?.ptr!==e.pointerId)return;
    handle.style.transform='translateY('+Math.max(-50,Math.min(50,(e.clientY-drag.y)*.55))+'px)';
    handle.style.background='#d6f4ec';handle.style.borderRadius='8px';handle.style.position='relative';handle.style.zIndex='2';
    const scroller=getComputedStyle(pane).overflowY==='visible'?box:pane;
    const rect=scroller.getBoundingClientRect();
    if(e.clientY<rect.top+34)scroller.scrollTop-=14;
    if(e.clientY>rect.bottom-34)scroller.scrollTop+=14;
    const rows=[...stack.children];
    let best=i,dist=Infinity;
    rows.forEach((row,j)=>{const b=row.getBoundingClientRect(),d=Math.abs(e.clientY-b.top-b.height/2);if(d<dist){dist=d;best=j}row.style.boxShadow=''});
    drag.to=best;
    if(best!==i)rows[best].style.boxShadow='inset 0 '+(best<i?3:-3)+'px #008376';
   };
   handle.onpointerup=e=>{
    if(drag?.ptr!==e.pointerId)return;
    e.preventDefault();
    if(e.pointerType==='touch')lastTouchDrop=performance.now();
    move(g,i,drag.to);drag=null;draw();
   };
   handle.onlostpointercapture=handle.onpointercancel=()=>{if(drag){drag=null;draw()}};
   for(const step of [-1,1]){
    const b=document.createElement('button');b.type='button';b.textContent=step<0?'↑':'↓';
    b.setAttribute('aria-label',(step<0?'Monter ':'Descendre ')+g.labels[id]);b.disabled=i+step<0||i+step>=g.nodes.length;
    b.onclick=()=>{move(g,i,i+step);draw();const row=pane.querySelectorAll('.ao-body > div')[editor.indexOf(g)].children[i+step];const target=row.querySelectorAll('button')[step<0?0:1];(target.disabled?row.querySelector('button:enabled'):target).focus()};
    r.append(b);
   }
   stack.append(r);
  });
 }
}
box.querySelector('.ao-reset').onclick=()=>{
 for(const g of editor)draft[g.key]=g.nodes.map((_,i)=>i);
 draw();pane.scrollTop=0;info.textContent='Ordre d’origine rétabli. Enregistrez pour le conserver.';
};
box.querySelector('.ao-cancel').onclick=()=>box.close();
const save=box.querySelector('.ao-save');
// A fast tap after a touch drop can deliver touchend without its compatibility click.
// Only consume a single, stationary tap that both starts and ends on Save.
let saveTap;
save.addEventListener('touchstart',e=>{
 saveTap=e.touches.length===1&&performance.now()-lastTouchDrop<500?e.touches[0]:null;
},{passive:true});
save.addEventListener('touchcancel',()=>{saveTap=null},{passive:true});
save.addEventListener('touchend',e=>{
 const start=saveTap,end=e.changedTouches[0];saveTap=null;
 if(!start||!end||e.touches.length||!e.cancelable||start.identifier!==end.identifier)return;
 if(Math.hypot(start.clientX-end.clientX,start.clientY-end.clientY)>10)return;
 if(document.elementFromPoint(end.clientX,end.clientY)!==save)return;
 e.preventDefault();save.click();
},{passive:false});
save.onclick=()=>{
 if(!box.open)return;
 if(activeKey!==prefix+route()){box.close();sync();return}
 const out=Object.fromEntries(Object.entries(draft).filter(([,a])=>a.some((x,i)=>x!==i)));
 try{if(Object.keys(out).length)localStorage.setItem(activeKey,JSON.stringify(out));else localStorage.removeItem(activeKey);memory.delete(activeKey)}
 catch{memory.set(activeKey,out);box.querySelector('.ao-cancel').textContent='Fermer';info.textContent='Stockage indisponible. Ordre conservé dans cette page uniquement.';apply(groups(route()),out);return}
 box.close();sync();
};
box.onclose=()=>{if(box.open)return;drag=null;lastTouchDrop=-Infinity;saveTap=null;editor=null;draft=null;pane.replaceChildren()};
let pending=false;
function schedule(){if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;sync()})}}
new MutationObserver(records=>{if(records.some(x=>!box.contains(x.target)))schedule()}).observe($(liv?'#livHost':'main'),{childList:true,subtree:true,attributes:true,attributeFilter:['aria-current','aria-pressed','hidden']});
new MutationObserver(schedule).observe(document.body,{attributes:true,attributeFilter:['class']});
window.addEventListener('storage',e=>{if(e.key===activeKey)schedule()});
sync();
})();
