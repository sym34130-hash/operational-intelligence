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
#ao-save-status{font-size:12px;color:#426471}#arrange:hover,#arrange[data-personal]{background:#e2f5ef;color:#006457;border-color:#72b6a8}
#arrange:before{content:'';width:13px;height:13px;background:linear-gradient(currentColor 0 0) 0 0/5px 5px,linear-gradient(currentColor 0 0) 100% 0/5px 5px,linear-gradient(currentColor 0 0) 0 100%/5px 5px,linear-gradient(currentColor 0 0) 100% 100%/5px 5px;background-repeat:no-repeat}
/* Direct editing uses a transparent hit area over the actual card; no modal or duplicate list. */
.ao-stack:not([hidden]){display:flex!important;align-items:stretch!important;flex-direction:column;min-width:0}.ao-stack>*{max-width:100%}
#cockpit.ao-custom>article.panel:not(#oi-linked){grid-column:auto!important}
.ao-custom>*{min-width:0}
body.ao-editing #arrange{background:#e2f5ef;color:#006457;border-color:#72b6a8}
body.ao-editing{padding-bottom:100px!important}
#ao-layer{position:fixed;inset:0;pointer-events:none;z-index:2000;overflow:hidden}
#ao-layer[hidden],#arrange-box[hidden]{display:none!important}
#ao-layer .ao-target{position:absolute;box-sizing:border-box;pointer-events:auto;cursor:grab;touch-action:pan-y;border:2px dashed #008476;border-radius:12px;background:#19b29e09;user-select:none;transition:background .12s}
#ao-layer .ao-target:hover,#ao-layer .ao-target:focus-within{border-style:solid;background:#19b29e14}
#ao-layer .ao-target.ao-source{border-style:solid;border-color:#00695c;background:#23c2a623;cursor:grabbing}
#ao-layer .ao-target.ao-offscreen{pointer-events:none;border:0;opacity:0}
#ao-layer .ao-grip{position:absolute;top:3px;right:3px;display:grid;place-items:center;min-width:32px;min-height:32px;width:32px;height:32px;border:1px solid #006c61;border-radius:8px;background:#e9fff7;color:#005c52;font:700 19px/1 system-ui;cursor:grab;touch-action:none;padding:0;box-shadow:0 2px 6px #112c3933}
#ao-layer .ao-parent>.ao-grip{left:3px;right:auto}
#ao-layer .ao-grip:focus-visible,#arrange-box button:focus-visible{outline:3px solid #f8c460;outline-offset:2px}
#ao-layer .ao-ghost{position:absolute;pointer-events:none;display:flex;align-items:center;gap:8px;max-width:min(270px,75vw);padding:10px 14px;border:1px solid #7ac5b9;border-radius:12px;background:#123d3e;color:white;font:650 13px/1.35 system-ui;box-shadow:0 12px 30px #102e3980;white-space:normal;overflow-wrap:anywhere;z-index:99}
#ao-layer .ao-ghost[hidden]{display:none}
#arrange-box{position:fixed;z-index:2001;bottom:max(12px,env(safe-area-inset-bottom));left:50%;transform:translateX(-50%);width:max-content;max-width:calc(100vw - 20px);padding:10px 13px;box-sizing:border-box;border:1px solid #afd3ce;border-radius:15px;background:#fff;color:#163441;box-shadow:0 8px 26px #102e3940;display:flex;flex-flow:row wrap;gap:8px 12px;align-items:center;font:13px/1.35 system-ui;text-align:left}
#arrange-box .ao-help{font-weight:650;max-width:280px;color:#254d53}
#arrange-box .ao-foot{display:flex;gap:7px;align-items:center;flex-wrap:wrap}
#arrange-box .ao-info{flex:1 0 100%;font-size:12px;color:#426471}
#arrange-box button{border:1px solid transparent;min-height:36px;border-radius:8px;padding:7px 10px;background:#eff5f7;color:#154759;font:650 13px system-ui;cursor:pointer;white-space:nowrap;touch-action:manipulation}
#arrange-box button:hover{background:#dcebef}
#arrange-box .ao-save{background:#006b61;color:white}
#arrange-box .ao-reset{background:transparent;border-color:#d6e5e5}
@media(max-width:600px){
 body.ao-editing{padding-bottom:130px!important}
 #arrange-box{bottom:max(6px,env(safe-area-inset-bottom));width:calc(100vw - 12px);padding:8px;gap:4px 8px;justify-content:center}
 #arrange-box .ao-help{max-width:none;flex-basis:100%;text-align:center;font-size:12px}
 #arrange-box .ao-info{text-align:center}
 #arrange-box button{padding:6px 8px;font-size:12px}
 #ao-layer .ao-grip{min-width:34px;min-height:34px;width:34px;height:34px}
}
@media(max-height:460px){
 #arrange-box{bottom:4px;gap:2px 8px;padding:6px}
 #arrange-box .ao-help{font-size:11px}
 #arrange-box .ao-info{font-size:11px}
}
@media(prefers-reduced-motion:reduce){#ao-layer .ao-target{transition:none}}
@media print{#arrange,#arrange-box,#ao-layer{display:none!important}body.ao-editing{padding-bottom:0!important}}
`;
document.head.append(css);
const box=document.createElement('section');box.id='arrange-box';box.hidden=true;box.setAttribute('role','region');box.setAttribute('aria-label','Organisation de la page');
box.innerHTML='<div class="ao-help" id="arrange-help">Glissez les blocs dans leur zone. Flèches sur une poignée au clavier.</div><div class="ao-foot"><button class="ao-reset" type="button">Ordre par défaut</button><button class="ao-cancel" type="button">Annuler</button><button class="ao-save" type="button">Terminer</button></div><div class="ao-info" role="status" aria-atomic="true"></div>';
const info=box.querySelector('.ao-info');
const layer=document.createElement('div');layer.id='ao-layer';layer.hidden=true;layer.setAttribute('role','group');layer.setAttribute('aria-label','Poignées des blocs de la page');
const ghost=document.createElement('div');ghost.className='ao-ghost';ghost.hidden=true;ghost.setAttribute('aria-hidden','true');
layer.append(ghost);document.body.append(box,layer);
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
let numbered=[],styled=[],activeKey='',draft=null,editor=null,drag=null,items=[],selected=null,paintFrame=0,scrollFrame=0,snapshot=null;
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
function inPresentation(){return document.body.classList.contains('oi-present')||document.body.classList.contains('presenting')||document.body.classList.contains('initial-loading')}
function currentGroups(){return editor&&editor.every(g=>g.host.isConnected&&g.nodes.every(n=>n.isConnected&&n.parentElement===g.host&&n.getClientRects().length))}
function sync(){
 const id=route(),bar=$(liv?'#workspaceBar .workspace-scope':'.oi-workspace-controls');
 if(!id||!bar){if(editor)end(false,false);return}
 let btn=$('#arrange');
 if(!btn){btn=document.createElement('button');btn.id='arrange';btn.type='button';btn.textContent='Organiser';btn.setAttribute('aria-pressed','false');btn.setAttribute('aria-controls','arrange-box');btn.onclick=()=>editor?end(false):openEditor();bar.append(btn)}
 window.OIDaily?.sync(id,bar,liv);
 const key=prefix+id;
 if(editor){
  if(activeKey===key&&!inPresentation()&&!document.body.classList.contains('results-loading')&&currentGroups()){
   if(btn.getAttribute('aria-pressed')!=='true')btn.setAttribute('aria-pressed','true');schedulePaint();return;
  }
  end(false,false);
 }
 activeKey=key;
 const notice=$('#ao-save-status');if(notice&&notice.dataset.key!==key)notice.remove();
 const saved=read(key);
 btn.disabled=document.body.classList.contains('results-loading');
 if(btn.getAttribute('aria-pressed')!=='false')btn.setAttribute('aria-pressed','false');
 if(btn.textContent!=='Organiser')btn.textContent='Organiser';
 btn.toggleAttribute('data-personal',Object.keys(saved).length>0);
 if(id==='ko'||styled.length||Object.keys(saved).length)apply(groups(id),saved);
}
function positionItems(){
 if(!editor)return;
 for(const item of items){
  const r=item.node.getBoundingClientRect();
  let l=Math.max(0,r.left),t=Math.max(0,r.top),x=Math.min(innerWidth,r.right),y=Math.min(innerHeight,r.bottom);
  // Respect internal clipping (e.g. a scrollable panel) as well as the viewport.
  for(let parent=item.node.parentElement;parent&&parent!==document.body;parent=parent.parentElement){
   const style=getComputedStyle(parent);
   if(/auto|scroll|hidden|clip/.test(style.overflowX)||/auto|scroll|hidden|clip/.test(style.overflowY)){
    const q=parent.getBoundingClientRect();
    if(/auto|scroll|hidden|clip/.test(style.overflowX)){l=Math.max(l,q.left);x=Math.min(x,q.right)}
    if(/auto|scroll|hidden|clip/.test(style.overflowY)){t=Math.max(t,q.top);y=Math.min(y,q.bottom)}
   }
  }
  const bar=$('#workspaceBar');
  if(bar&&getComputedStyle(bar).position==='sticky'){
   const b=bar.getBoundingClientRect();
   if(b.top<=1&&b.right>l&&b.left<x)t=Math.max(t,b.bottom);
  }
  y=Math.min(y,box.getBoundingClientRect().top-4);
  const visible=x-l>=12&&y-t>=12;
  item.hit.classList.toggle('ao-offscreen',!visible);
  Object.assign(item.hit.style,{left:(visible?l:0)+'px',top:(visible?t:0)+'px',width:(visible?x-l:0)+'px',height:(visible?y-t:0)+'px'});
  const order=draft[item.group.key],pos=order.indexOf(item.id);
  item.hit.dataset.position=String(pos);
  const title='Déplacer '+item.group.labels[item.id]+' · '+item.group.title+' · position '+(pos+1)+' sur '+order.length;
  item.grip.setAttribute('aria-label',title);
  item.grip.title=title+' (flèches pour déplacer)';
 }
}
function schedulePaint(){
 if(!paintFrame&&editor)paintFrame=requestAnimationFrame(()=>{paintFrame=0;positionItems()});
}
function selection(item){
 selected=item;
 info.textContent=item.group.labels[item.id]+' · '+item.group.title+' · position '+(draft[item.group.key].indexOf(item.id)+1)+' sur '+item.group.nodes.length;
}
function move(item,to){
 const g=item.group,order=draft[g.key],from=order.indexOf(item.id);
 if(to<0||to>=order.length||from===to)return;
 order.splice(to,0,order.splice(from,1)[0]);
 apply(editor,draft);selection(item);positionItems();
}
function createItem(g,n,id){
 const hit=document.createElement('div');hit.className='ao-target';
 hit.dataset.group=g.key;hit.dataset.node=String(id);
 const grip=document.createElement('button');grip.className='ao-grip';grip.type='button';grip.textContent='⠿';grip.setAttribute('aria-describedby','arrange-help');grip.setAttribute('aria-keyshortcuts','ArrowUp ArrowDown ArrowLeft ArrowRight');
 hit.append(grip);layer.insertBefore(hit,ghost);
 const item={group:g,node:n,id,hit,grip,inert:n.inert};
 // Underlying charts, links and form fields must not be activated in edit mode.
 n.inert=true;
 hit.onpointerdown=e=>{
  if(e.button!==0||drag||e.pointerType==='touch'&&e.target!==grip)return;
  e.preventDefault();e.stopPropagation();
  hit.setPointerCapture(e.pointerId);selection(item);
  drag={item,ptr:e.pointerId,x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY,before:draft[g.key].slice(),started:false};
 };
 hit.onpointermove=e=>{
  if(!drag||drag.ptr!==e.pointerId||drag.item!==item)return;
  e.preventDefault();drag.x=e.clientX;drag.y=e.clientY;
  if(!drag.started&&Math.hypot(drag.x-drag.startX,drag.y-drag.startY)<6)return;
  if(!drag.started){
   drag.started=true;hit.classList.add('ao-source');ghost.textContent='⠿  '+g.labels[id];ghost.hidden=false;
   animateDrag();
  }
  updateDrag();
 };
 hit.onpointerup=e=>{
  if(!drag||drag.ptr!==e.pointerId)return;
  e.preventDefault();stopDrag(false);
 };
 hit.onpointercancel=hit.onlostpointercapture=()=>{if(drag?.item===item)stopDrag(true)};
 grip.onfocus=()=>{
  const r=n.getBoundingClientRect(),footer=box.getBoundingClientRect();
  // Offscreen grips can be reached with Tab. Bring the real card into view.
  if(r.top<0||r.bottom>footer.top&&r.top>footer.top-60)n.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
  positionItems();selection(item);
 };
 grip.onclick=e=>{e.preventDefault();selection(item)};
 grip.onkeydown=e=>{
  const delta=({ArrowUp:-1,ArrowLeft:-1,ArrowDown:1,ArrowRight:1})[e.key];if(!delta)return;
  e.preventDefault();e.stopPropagation();move(item,draft[g.key].indexOf(id)+delta);
  const r=n.getBoundingClientRect();if(r.top<0||r.top>box.getBoundingClientRect().top-50)n.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
  positionItems();
 };
 return item;
}
function updateDrag(){
 if(!drag?.started)return;
 const {item,x,y}=drag,order=draft[item.group.key];
 // Hover the actual destination card. Reflow immediately so the other cards move around it.
 const rects=item.group.nodes.map(n=>n.getBoundingClientRect());
 const candidate=rects.findIndex((r,i)=>{const h=items.find(k=>k.group===item.group&&k.id===i)?.hit.getBoundingClientRect();return i!==item.id&&h&&h.width>=12&&h.height>=12&&x>=h.left&&x<=h.right&&y>=h.top&&y<=h.bottom});
 if(candidate>=0){
  const prev=drag.lastMove;
  // Reflow can put a different-sized card underneath a stationary pointer.
  // Require a genuine new gesture/scroll before accepting another insertion.
  if(!prev||Math.hypot(x-prev.x,y-prev.y)>=32||Math.abs(window.scrollY-prev.scroll)>=48){
   move(item,order.indexOf(candidate));drag.lastMove={x,y,scroll:window.scrollY};
  }
 }
 ghost.style.left=Math.max(4,Math.min(innerWidth-ghost.offsetWidth-4,x+14))+'px';
 ghost.style.top=Math.max(4,Math.min(box.getBoundingClientRect().top-ghost.offsetHeight-5,y+14))+'px';
}
function animateDrag(){
 if(scrollFrame)return;
 const tick=()=>{
  scrollFrame=0;if(!drag?.started)return;
  const limit=Math.min(innerHeight,box.getBoundingClientRect().top);
  const y=drag.y,d=y<50?-Math.min(17,(50-y)/3):y>limit-50?Math.min(17,(y-(limit-50))/3):0;
  if(d){const before=window.scrollY;window.scrollBy(0,d);if(window.scrollY!==before){positionItems();updateDrag()}}
  scrollFrame=requestAnimationFrame(tick);
 };
 scrollFrame=requestAnimationFrame(tick);
}
function stopDrag(cancel){
 if(!drag)return;
 const {item,before}=drag;drag=null;
 if(scrollFrame){cancelAnimationFrame(scrollFrame);scrollFrame=0}
 item.hit.classList.remove('ao-source');ghost.hidden=true;
 if(cancel&&editor){draft[item.group.key]=before;apply(editor,draft);selection(item);positionItems()}
}
let observer=null;
function openEditor(){
 if(document.body.classList.contains('results-loading')||inPresentation()||editor)return;
 const id=route();if(!id)return;activeKey=prefix+id;
 editor=groups(id);draft={};snapshot=read(activeKey);
 for(const g of editor)draft[g.key]=sequence(g,snapshot);
 document.body.classList.add('ao-editing');box.hidden=false;layer.hidden=false;
 $('#arrange')?.setAttribute('aria-pressed','true');
 
 info.textContent=editor.length?'Disposition propre à cet onglet. Terminez pour conserver vos changements.':'Aucun bloc disponible sur cette sélection.';
 items=[];
 // Draw outer regions first; nested cards stay directly manipulable.
 const sorted=editor.flatMap(g=>g.nodes.map((n,i)=>({g,n,i,depth:editor.filter(h=>h!==g&&h.nodes.some(k=>k.contains(n))).length}))).sort((a,b)=>a.depth-b.depth);
 for(const {g,n,i} of sorted)items.push(createItem(g,n,i));
 for(const item of items)if(items.some(k=>k!==item&&item.node.contains(k.node)))item.hit.classList.add('ao-parent');
 if(window.ResizeObserver){observer=new ResizeObserver(schedulePaint);for(const g of editor)observer.observe(g.host)}
 apply(editor,draft);positionItems();box.querySelector('.ao-save').focus({preventScroll:true});
}
function end(save,focus=true){
 if(!editor)return;
 const key=activeKey,current=route()&&prefix+route()===key;
 stopDrag(false);
 const list=editor,out=Object.fromEntries(Object.entries(draft).filter(([,a])=>a.some((x,i)=>x!==i)));
 if(observer){observer.disconnect();observer=null}
 for(const item of items){item.node.inert=item.inert;item.hit.remove()}
 items=[];editor=null;draft=null;selected=null;snapshot=null;
 if(paintFrame){cancelAnimationFrame(paintFrame);paintFrame=0}
 layer.hidden=true;box.hidden=true;document.body.classList.remove('ao-editing');
 const btn=$('#arrange');btn?.setAttribute('aria-pressed','false');
 if(save&&current){
  $('#ao-save-status')?.remove();
  try{if(Object.keys(out).length)localStorage.setItem(key,JSON.stringify(out));else localStorage.removeItem(key);memory.delete(key)}
  catch{memory.set(key,out);const msg=document.createElement('span');msg.id='ao-save-status';msg.dataset.key=key;msg.setAttribute('role','status');msg.textContent='Disposition conservée dans cette page uniquement.';btn?.parentElement?.append(msg)}
 }
 if(current)apply(list.filter(g=>g.host.isConnected&&g.nodes.every(n=>n.isConnected&&n.parentElement===g.host)),read(key));
 if(btn){btn.toggleAttribute('data-personal',Object.keys(read(key)).length>0);if(focus)btn.focus({preventScroll:true})}
}
box.querySelector('.ao-reset').onclick=()=>{
 if(!editor)return;stopDrag(false);
 for(const g of editor)draft[g.key]=g.nodes.map((_,i)=>i);
 apply(editor,draft);positionItems();info.textContent='Ordre d’origine rétabli. Terminez pour le conserver.';
};
box.querySelector('.ao-cancel').onclick=()=>end(false);
box.querySelector('.ao-save').onclick=()=>end(true);
window.addEventListener('keydown',e=>{if(editor&&e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();if(drag)stopDrag(true);else end(false)}},true);
window.addEventListener('scroll',schedulePaint,true);
window.addEventListener('resize',schedulePaint);
window.addEventListener('oi-session-end',()=>end(false,false));
let pending=false;
function schedule(){if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;sync()})}}
new MutationObserver(records=>{if(records.some(x=>!box.contains(x.target)&&!layer.contains(x.target)))schedule()}).observe($(liv?'#livHost':'main'),{childList:true,subtree:true,attributes:true,attributeFilter:['aria-current','aria-pressed','hidden']});
new MutationObserver(schedule).observe(document.body,{attributes:true,attributeFilter:['class']});
window.addEventListener('storage',e=>{if(e.key===activeKey){if(editor)end(false,false);schedule()}});
sync();
})();
