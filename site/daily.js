/* Shared reading aids. The app supplies the figures, the active scope and the actions.
   No workbook value, extra rule or display preference is stored by this module. */
(() => {
 'use strict';
 const style = document.createElement('style');
 style.textContent = `
 #day-guide,.day-period,#priorityline .day-period,#livHost .day-period{font:650 13px/1.3 system-ui;cursor:pointer;border:1px solid #bdd1d7;background:#fff;color:#154759;border-radius:9px;min-height:36px;padding:7px 11px;white-space:nowrap;display:inline-flex;align-items:center;gap:7px;box-shadow:none}
 #day-guide::before{content:'?';display:inline-grid;place-items:center;width:15px;height:15px;border-radius:50%;border:1.5px solid currentColor;font:bold 12px system-ui}
 #day-guide:hover,#priorityline .day-period:hover,#livHost .day-period:hover{background:#e2f5ef;color:#006457;border-color:#72b6a8}
 #priorityline .day-heading,#livHost .day-heading{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin:0 0 9px}
 #priorityline .day-heading h2,#livHost .day-heading h2{color:#143947;font:700 18px/1.3 system-ui;margin:0;letter-spacing:-.3px}
 #priorityline .day-period,#livHost .day-period{min-height:30px;font-size:12px;padding:5px 10px;background:transparent;border-color:#aabfc6}
 .day-range,.day-done{font:550 13px/1.4 system-ui;color:#415f6a}
 .day-done{margin-inline-start:auto}
 #livHost .day-heading .queue{display:flex;flex-flow:row wrap;gap:7px;align-items:center;padding:0;border:0;margin:0 0 0 auto;min-width:0}
 #priorityline .day-primary,#livHost .day-heading .queue button{display:inline-flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:7px;box-shadow:none;font:650 14px/1.35 system-ui;color:white;border:1px solid #00685e;background:#00685e;border-radius:9px;min-height:38px;min-width:0;padding:7px 13px}
 #priorityline .day-primary{margin-left:auto}
 #livHost .day-heading .queue button:disabled{background:transparent;border:0;color:#415f6a;opacity:1;padding-inline:5px;cursor:default}
 #livHost .day-heading .queue button :is(.queue-text,.queue-arrow,.queue-count){color:inherit;font:inherit;line-height:1.35;display:inline;width:auto;min-width:0}
 #livHost .day-heading .queue button:disabled .queue-arrow{display:none}
 #priorityline .day-primary:hover,#livHost .day-heading .queue button:enabled:hover{background:#005047}
 #livHost .day-heading #openPending:enabled{color:#78410e;background:#fff4db;border-color:#dcab68}
 #livHost .day-heading #openPending:enabled:hover{background:#ffe5b8}
 #livHost .liv-attention-grid button,#priorityline .oi-brief-card{position:relative;min-width:0;min-height:104px;gap:4px;padding:12px 15px;box-shadow:none}
 #priorityline .oi-brief-card small,#livHost .liv-attention-grid button small{padding-right:21px;line-height:1.35;font-size:13px;text-align:left}
 #priorityline .oi-brief-card strong,#livHost .liv-attention-grid button strong{font:700 clamp(19px,1.9vw,25px)/1.15 system-ui;letter-spacing:-.6px}
 #livHost .liv-attention-grid button.negative strong{color:#8c3028}
 #livHost .liv-attention-grid button.positive strong{color:#126657}
 #priorityline .oi-brief-card span,#livHost .liv-attention-grid button span{font:500 12.5px/1.35 system-ui;color:#476271;text-align:left}
 #livHost .liv-attention-grid button::after,#priorityline .oi-brief-card::after{content:'';position:absolute;top:17px;right:17px;width:7px;height:7px;border-right:2px solid #12665d;border-top:2px solid #12665d;transform:rotate(45deg)}
 .day-empty{padding:10px 12px;background:#fff;border-radius:8px;color:#294a58}
 #livHost .liv-attention:has(.day-empty) .liv-attention-grid{display:none}
 #day-guide:focus-visible,#day-dialog button:focus-visible,.day-heading button:focus-visible,.day-anchor:focus{outline:3px solid #06746c!important;outline-offset:3px}
 #day-dialog{padding:0;width:min(520px,94vw);max-width:94vw;max-height:88dvh;margin:auto;border:1px solid #c9dbdf;border-radius:18px;color:#143442;background:white;box-shadow:0 20px 70px #041e3450;font:14px/1.45 system-ui;text-align:left;overflow:auto;overscroll-behavior:contain}
 #day-dialog::backdrop{background:#0b223997}
 #day-dialog .day-top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:15px 20px;background:#eff7f6;position:sticky;top:0;z-index:1}
 #day-dialog h2{font:700 20px/1.25 system-ui;margin:0;letter-spacing:-.4px;color:#133646}
 #day-dialog h3{margin:12px 0 6px;font:700 14px/1.4 system-ui;color:#153746}
 #day-dialog button{background:white;border:1px solid #c2d5da;border-radius:8px;color:#0b534e;text-align:left;font:600 13px/1.4 system-ui;padding:7px 11px;min-height:36px;cursor:pointer;white-space:normal;overflow-wrap:anywhere;box-shadow:none}
 #day-dialog button:hover{background:#e4f6ef;border-color:#559f90}
 #day-dialog .day-body{padding:14px 20px 18px}
 #day-dialog p{color:#365563;font:14px/1.5 system-ui;margin:0 0 8px}
 #day-dialog .day-list{display:grid;gap:5px}
 #day-dialog .day-list button{display:flex;align-items:center;justify-content:space-between;gap:9px}
 #day-dialog .day-list button::after{content:'↓'}
 #day-dialog details{display:block;color:#365563;font-size:13px;margin:14px 0 0;padding-top:10px;border-top:1px solid #d5e5e5}
 #day-dialog summary{cursor:pointer;font-weight:650;color:#0b534e;padding:4px 0}
 #day-dialog dt{font-weight:700;margin-top:8px}
 #day-dialog dd{margin:1px 0}
 #livHost .workspace-scope,.oi-workspace-controls{flex-wrap:wrap;gap:7px}
 body.initial-loading #day-guide,body.oi-present #day-guide,body.presenting #day-guide{display:none}
 @media(min-width:1000px){
  #livHost .cockpit-stage .cockpit-kpis .hero-otif .number{font-size:clamp(38px,3.35vw,52px)!important}
  #livHost .cockpit-stage .cockpit-kpis .kpi{padding-block:7px;min-height:0}
  #livHost .cockpit-stage{padding-block:12px}
  body:not(.oi-present):not(.initial-loading) .oi-workspace-controls:has(#arrange){float:left;position:relative;z-index:3;max-width:61%;margin:0 8px 5px 0}
  body:not(.oi-present):not(.initial-loading) .filter-shell{min-height:42px}
  .filter-shell #filterbody,.filter-shell .filter-buttons+.filter,.filter-shell+.scope{clear:both}
 }
 @media(max-width:850px){
  #priorityline .day-heading,#livHost .day-heading{gap:6px}
  #livHost .day-heading .queue{margin:0;width:100%}
  #livHost .day-heading .queue button,#priorityline .day-primary{font-size:13px;padding:7px 10px}
  #priorityline .day-primary{margin-left:0}
  #day-guide{font-size:12px;padding:6px 8px}
  #priorityline .oi-brief-grid,#livHost .liv-attention-grid{display:grid;grid-template-columns:1fr;gap:6px}
  #livHost .liv-attention-grid button,#priorityline .oi-brief-card{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:4px 8px;min-height:0;padding:10px 26px 10px 10px}
  #livHost .liv-attention-grid button small,#priorityline .oi-brief-card small{padding:0;font-size:12px}
  #livHost .liv-attention-grid button strong,#priorityline .oi-brief-card strong{font-size:17px;max-width:42vw;overflow-wrap:anywhere}
  #livHost .liv-attention-grid button span,#priorityline .oi-brief-card span{grid-column:1/-1;font-size:12px}
  #livHost .liv-attention-grid button::after,#priorityline .oi-brief-card::after{right:11px;top:16px}
  #priorityline .day-heading h2,#livHost .day-heading h2{font-size:16px}
  .day-range{font-size:12px}
 }
 #priorityline .day-lead,#livHost .day-lead{width:100%;margin:0 0 9px;min-height:42px;padding:9px 15px;display:flex;align-items:center;gap:6px 12px;flex-wrap:wrap;border:1px solid #bfdcd6;border-radius:10px;background:#e4f4ef;color:#143d42;box-shadow:none;font:550 13px/1.35 system-ui;text-align:left;overflow-wrap:anywhere;white-space:normal;cursor:pointer}
 #priorityline .day-lead:hover,#livHost .day-lead:hover{background:#d5eee6;border-color:#6da99f}
 #priorityline .day-lead b,#livHost .day-lead b{color:#005d53;margin-left:auto}
 #priorityline .day-lead strong,#livHost .day-lead strong{font:720 14px/1.35 system-ui;color:#12383a}
 #priorityline .day-lead:focus-visible,#livHost .day-lead:focus-visible{outline:3px solid #06746c;outline-offset:2px}
 @media(min-width:1120px){
  body:not(.oi-present):not(.initial-loading) main .oi-workspace-controls:has(#arrange){float:left;justify-content:start;max-width:60%;width:auto;margin-right:10px;clear:both}
  body.oi-data-route:not(.oi-present):not(.initial-loading) main .oi-workspace-controls:has(#arrange),body:not(.oi-present):not(.initial-loading) main .oi-workspace-controls:has(+.filter-shell .mobile-open){float:none;max-width:100%}
  body:not(.oi-present):not(.initial-loading) main .filter-shell:not(:has(.mobile-open)){clear:none;margin-top:3px;min-height:0}
  .oi-data-route #oi-data-page{clear:both}
 }
 @media(max-width:650px){
  #livHost #shell aside{display:grid;grid-template-columns:1fr auto auto;gap:5px 10px;padding-block:6px}
  #livHost #shell aside .brand{padding:0;gap:6px}
  #livHost #shell aside .brand-mark,#livHost #shell aside .brand-copy span{display:none}
  #livHost #nav{grid-column:1/-1;grid-row:2}
  #livHost #shell aside :is(.liv-return,.liv-reopen){margin:0;display:flex;align-items:center;font-size:12px;min-height:34px;padding:4px 8px;white-space:normal}
  #livHost main header{margin-block:0 4px;gap:4px}
  #livHost main header h1{font-size:20px}
  #livHost #workspaceBar{flex-wrap:wrap;margin-bottom:6px;padding-block:6px}
  #livHost .workspace-scope{gap:4px;flex:1}
  #livHost .workspace-path:has(#journeyBack[hidden]){display:none}
  #livHost .workspace-path:has(#journeyBack:not([hidden])){flex-basis:100%}
  #livHost .reading-tools .chip{display:none}
  #livHost .reading-tools{flex:0 1 auto}
  #livHost .cockpit-stage{padding:10px}
  #livHost .cockpit-stage .cockpit-kpis .kpi{padding:5px 7px;min-height:0}
  #livHost #scope{margin-block:4px 9px}
  body:not(.initial-loading):not(.oi-present) .header-actions{gap:5px}
  body:not(.initial-loading):not(.oi-present) .header-actions :is(button,summary,a){font-size:11px;padding-inline:6px}
  body:not(.initial-loading):not(.oi-present) .nav button .navicon{display:none}
  body:not(.initial-loading):not(.oi-present) .nav button{justify-content:center;text-align:center;padding:5px 2px;min-height:40px}
  #livHost .day-heading .queue{gap:5px}
  #livHost .day-heading #openPending{font-size:12px}
  #priorityline .day-lead,#livHost .day-lead{padding:8px 10px;gap:4px 8px;font-size:12px}
  #priorityline .day-lead span:first-child,#livHost .day-lead span:first-child{width:100%}
  #priorityline .day-lead b,#livHost .day-lead b{margin-left:0}
  .oi-workspace-controls:has(#arrange){justify-content:flex-start;column-gap:5px}
  .oi-workspace-controls #oi-reading{margin-right:auto}
  #day-guide::before{display:none}
  .oi-workspace-controls #oi-reading button,.oi-workspace-controls #day-guide,.oi-workspace-controls #arrange{font-size:12px;padding:6px;min-height:36px}
  .oi-workspace-controls #oi-reading button{min-width:0}
 }
 @media(max-width:366px){.oi-workspace-controls #oi-reading{order:2;width:100%;justify-content:center}}
 @media print{#day-guide,#day-dialog,.day-period{display:none!important}}
 `;
 document.head.append(style);
 const make=(tag,label)=>{const n=document.createElement(tag);if(label)n.textContent=label;return n};
 const modal=make('dialog');modal.id='day-dialog';modal.setAttribute('aria-labelledby','day-title');
 const top=make('div'),title=make('h2'),close=make('button','Fermer'),body=make('div');
 top.className='day-top';title.id='day-title';body.className='day-body';close.type='button';
 close.onclick=()=>modal.close();top.append(title,close);modal.append(top,body);document.body.append(modal);
 modal.addEventListener('close',()=>body.replaceChildren());
 const tips={
  menu:['Cockpit','Choisissez un mois dans « Période » pour le comparer au précédent. « À qualifier » ouvre les positions à retrouver dans Excel. Le premier motif décrit un écart, sans attribuer de responsabilité.'],
  pilot:['Performance','Croisez volume et taux de KO restants. Consultez le classement des expéditeurs pour situer leur contribution.'],
  dist:['Performance','Repérez les voyages qui cumulent un volume et un taux de KO élevés. Ouvrez leur détail avant de contacter une agence.'],
  diagnostic:['Diagnostic','Partez du motif, puis vérifiez les responsabilités et les actions enregistrées. Un motif seul ne désigne aucun responsable.'],
  diag:['Diagnostic','Consultez les responsabilités appliquées, puis les actions. Les codes AQ permettent de retrouver les anomalies par expéditeur.'],
  network:['Performance des agences','Le classement des agences de livraison se trie indépendamment de la carte. Choisissez le nombre de KO pour la charge, le taux pour la fréquence ou les positions pour le volume traité.'],
  net:['Performance des agences','Le réseau des agences de facturation exclut Agen. La prestation locale figure à part. La carte montre les KO avant neutralisation par département expéditeur. Le classement propose trois tris.'],
  history:['Historique','Comparez des périodes de même durée. Le dernier mois peut être incomplet. Vérifiez les semaines concernées avant de conclure à une récurrence.'],
  ko:['Traitement KO','Recherchez le numéro de position. Les filtres du registre affinent la liste. Pour modifier une qualification, retrouvez la position dans Excel, actualisez et enregistrez le classeur, puis réimportez-le.'],
  data:['Données','Contrôlez le fichier actif, sa date et ses volumes avant le point d’équipe. Cet onglet couvre le classeur complet, quels que soient les filtres.']
 };
 tips.home=tips.menu;
 tips['home-exec']=tips['menu-exec']=['Cockpit · Direction','Présentez le résultat final et sa tendance. Passez en mode Exploitation pour examiner les écarts et les positions à qualifier.'];
 function locate(node){
  modal.close();
  requestAnimationFrame(()=>{
   if(!node.isConnected)return;
   if(!node.hasAttribute('tabindex')&&node.tagName!=='SUMMARY'){
    node.tabIndex=-1;node.addEventListener('blur',()=>node.removeAttribute('tabindex'),{once:true});
   }
   node.classList.add('day-anchor');node.addEventListener('blur',()=>node.classList.remove('day-anchor'),{once:true});
   node.focus({preventScroll:true});node.scrollIntoView({block:'center'});
  });
 }
 function explain(id,liv){
  const [name,tip]=tips[id];title.textContent='Repères · '+name;body.replaceChildren(make('p',tip));
  const root=document.querySelector(liv?'#content':'main'),list=make('div');list.className='day-list';
  const labels=new Set(),sections=[...root.querySelectorAll('h2,.bundle-title,article.panel>summary,details.context-details>summary,.oi-crossbar strong')].filter(n=>n.getClientRects().length&&!n.closest('.filter-shell,dialog,.workspace-intro,.oi-technical,[hidden]'));
  sections.sort((a,b)=>a.getBoundingClientRect().top-b.getBoundingClientRect().top||a.getBoundingClientRect().left-b.getBoundingClientRect().left);
  for(const n of sections){
   const label=n.innerText.trim().replace(/\s+/g,' ').replace(/Agrandir$/,'').trim();
   if(!label||labels.has(label))continue;
   labels.add(label);const go=make('button',label);go.type='button';go.onclick=()=>locate(n);list.append(go);
  }
  if(list.childElementCount)body.append(make('h3','Accès direct'),list);
  const defs=make('details'),dl=make('dl');
  defs.append(make('summary','Comprendre les indicateurs'),dl);
  for(const [term,desc] of [
   ['OTIF final','Part des positions éligibles conformes après les neutralisations appliquées.'],
   ['KO avant neutralisation','Aussi appelés KO initiaux. Toutes les positions initialement en écart.'],
   ['KO après neutralisation','Aussi appelés KO restants. Une position qualifiée peut rester en écart.'],
   ['À qualifier',liv?'KO initiaux dont la responsabilité appliquée reste à renseigner.':'KO initiaux dont le contrôle indique « À qualifier ».'],
   liv?['Saisies non appliquées','Une saisie Excel diffère de l’état appliqué. Vérifiez le classeur et son actualisation.']:['Récurrence du cockpit','Au moins deux semaines consécutives avec KO initiaux, sur les douze dernières semaines renseignées au maximum.'],
   ['Organiser','Déplacez les blocs, puis enregistrez. Pour revenir à la disposition initiale, choisissez « Ordre par défaut » et enregistrez.']
  ])dl.append(make('dt',term),make('dd',desc));
  body.append(defs);modal.showModal();modal.scrollTop=0;
 }
 window.OIDaily={sync(id,bar,liv){
  if(!tips[id])return;
  let btn=bar.querySelector('#day-guide');
  if(!btn){btn=make('button','Repères');btn.type='button';btn.id='day-guide';btn.setAttribute('aria-haspopup','dialog');bar.append(btn)}
  if(btn.dataset.section!==id){
   if(modal.open)modal.close();
   btn.dataset.section=id;btn.onclick=()=>explain(id,liv);
  }
 }};
})();

// Monthly context has no effect on dashboard filters. All numbers are provided by the current import.
(()=>{
 'use strict';
 const months=['Janvier','Février','Mars','Avril','Mai','Juin','Juillet','Août','Septembre','Octobre','Novembre','Décembre'];
 const label=key=>{
  const parts=/^(\d{4})-(0[1-9]|1[0-2])$/.exec(key);
  if(parts)return months[+parts[2]-1]+' '+parts[1];
  const week=/^(\d{4})-S(\d{2})$/.exec(key);
  return week?'Semaine '+week[2]+' · '+week[1]:String(key||'');
 };
 const periodName=key=>label(key).replace(/ \d{4}$/,'');
 const count=new Intl.NumberFormat('fr-FR'),decimal=new Intl.NumberFormat('fr-FR',{minimumFractionDigits:2,maximumFractionDigits:2});
 const pct=x=>decimal.format(x)+' %';
 const el=(tag,txt,cls='')=>{const n=document.createElement(tag);if(txt)n.textContent=txt;if(cls)n.className=cls;return n};
 const style=el('style',`
 #rc-month-dialog {padding:0;width:min(482px,94vw);max-width:94vw;max-height:88dvh;margin:auto;border:1px solid #c9dbdf;border-radius:17px;color:#143442;background:white;box-shadow:0 20px 70px #041e3450;font:14px/1.45 system-ui;text-align:left;overflow:auto;overscroll-behavior:contain}
 #rc-month-dialog::backdrop{background:#0b223997}
 #rc-month-dialog header{display:flex;align-items:center;justify-content:space-between;gap:8px;position:sticky;top:0;padding:14px 18px;background:#eff7f6;color:#102e3e;box-shadow:none;border:0;height:auto}
 #rc-month-dialog h2{color:#133646;margin:0;font:700 19px/1.3 system-ui;letter-spacing:-.3px}
 #rc-month-dialog section{padding:16px 18px;background:white}
 #rc-month-dialog p{color:#385664;margin:3px 0 15px;font:14px/1.45 system-ui}
 #rc-month-dialog .rc-diff{color:#112f40;font:700 24px/1.25 system-ui;margin:0 0 8px;letter-spacing:-.4px}
 #rc-month-dialog .rc-row{background:#f4f7f8;display:grid;grid-template-columns:1fr auto;align-items:center;gap:3px 12px;padding:10px 12px;border-radius:10px;margin-bottom:6px;color:#183444}
 #rc-month-dialog .rc-row.active{background:#e5f4f1}
 #rc-month-dialog .rc-row strong{font:700 19px/1.3 system-ui;grid-row:span 2;color:#123442;text-align:right}
 #rc-month-dialog .rc-row small{color:#415e6d;font:13px/1.4 system-ui}
 #rc-month-dialog .rc-warning{padding:9px 11px;background:#fff3dc;border-radius:8px;color:#78410e}
 #rc-month-dialog .rc-note{margin-top:13px;font-size:13px;overflow-wrap:anywhere}
 #rc-month-dialog button{height:auto;min-height:36px;border-radius:9px;font:650 13px/1.35 system-ui;color:#124759;background:white;border:1px solid #b5cdd1;padding:8px 11px;cursor:pointer;white-space:normal}
 #rc-month-dialog button:hover{background:#e1f3ef}
 #rc-month-dialog button:focus-visible,button.rc-period:focus-visible{outline:3px solid #007667;outline-offset:3px}
 #priorityline .rc-compare small,#livHost .rc-compare small{white-space:normal;overflow:visible;text-overflow:unset}
 #priorityline .rc-compare span,#livHost .rc-compare span{font-variant-numeric:tabular-nums;white-space:normal;line-height:1.45;overflow-wrap:normal}
 #priorityline .rc-compare.rc-warn span,#livHost .rc-compare.rc-warn span{color:#794811}
 #priorityline .rc-compare.rc-none strong,#livHost .rc-compare.rc-none strong{font-size:17px;white-space:normal}
 #livHost .workspace-scope .rc-period:not([hidden]),.filter-shell .filter-buttons .rc-period:not([hidden]){display:inline-flex;align-items:center;gap:6px;border-radius:8px;padding:6px 9px;border:1px solid #92bfb9;background:#e8f6f3;color:#075c53;font:650 12px/1.35 system-ui;min-height:32px;max-width:100%;white-space:normal;cursor:pointer}
 .rc-period::after{content:'';display:block;width:6px;height:6px;margin:-3px 1px 0 2px;transform:rotate(45deg);border-right:1.5px solid currentColor;border-bottom:1.5px solid currentColor}
 .rc-period:hover:not([hidden]){box-shadow:inset 0 0 0 1px #007b6f}
 .filter-shell .filter-head .filter-buttons{flex-wrap:wrap;min-width:0}
 #livHost .workspace-scope,.filter-shell .filter-head{flex-wrap:wrap}
 .nav button[data-view="network"] .navtext,#livHost button[data-page="net"]{white-space:normal;line-height:1.28;overflow-wrap:normal}
 .nav button[data-view="network"] .navtext{min-width:0}
 #kpis .label,#livHost .kpi .label{white-space:normal;overflow-wrap:normal;line-height:1.35}
 @media(max-width:850px){#priorityline .rc-compare small,#livHost .rc-compare small{padding-right:0}#livHost #jumpPeriod,#rc-period{min-width:0}}
 @media(max-width:520px){#rc-month-dialog .rc-row strong{font-size:16px}#rc-month-dialog section{padding:14px}#rc-month-dialog .rc-row{gap:4px;padding:9px}#rc-month-dialog .rc-row small{grid-column:1/-1}#rc-month-dialog .rc-row strong{grid-row:span 1}}
 @media print{#rc-month-dialog,.rc-period{display:none!important}}
 `);
 document.head.append(style);
 function compare(btn,data){
  if(!btn||!data||!/^\d{4}-(0[1-9]|1[0-2])$/.test(data.month))return;
  const {month,eligible,finalOK,warning,blocked}=data;
  const [y,m]=month.split('-').map(Number);
  const prev=m===1?(y-1)+'-12':y+'-'+String(m-1).padStart(2,'0');
  const valid=i=>Number.isSafeInteger(eligible[i])&&eligible[i]>0&&Number.isSafeInteger(finalOK[i])&&finalOK[i]>=0&&finalOK[i]<=eligible[i];
  const calc=i=>valid(i)?100*finalOK[i]/eligible[i]:null;
  const rates=[calc(0),calc(1)],ok=!blocked&&rates.every(r=>r!==null);
  const delta=ok?rates[1]-rates[0]:null;
  const sign=delta>0?'+':delta<0?'−':'';
  const unit=Math.abs(delta)>=2?' pts':' pt';
  const diff=!ok?'':Math.abs(delta)>0&&Math.abs(delta)<.005?(delta<0?'Baisse':'Hausse')+' < 0,01 pt':sign+decimal.format(Math.abs(delta))+unit;
  const missing=!valid(0)?prev:month;
  const head='OTIF final · '+(m===1?label(prev):periodName(prev))+' → '+(m===1?label(month):periodName(month));
  const summary=blocked?'Sélection partielle':ok?diff:'Sans référence';
  const info=blocked?'Voir les filtres à ajuster':ok?pct(rates[0])+' → '+pct(rates[1])+(warning?' · Mois à vérifier':''):'Aucune position éligible en '+label(missing).toLowerCase();
  const original=btn.onclick;
  btn.classList.add('rc-compare');
  btn.classList.toggle('rc-warn',!!warning||!ok);
  btn.classList.toggle('rc-none',!ok);
  btn.classList.toggle('positive',ok&&delta>0);
  btn.classList.toggle('negative',ok&&delta<0);
  btn.dataset.month=month;btn.dataset.previous=prev;
  btn.setAttribute('aria-haspopup','dialog');
  btn.setAttribute('aria-label',[head,summary,info,'Détail de la comparaison'].join(' · '));
  btn.title='Détail de la comparaison mensuelle';
  btn.replaceChildren(el('small',head),el('strong',summary),el('span',info));
  btn.onclick=()=>{
   if(document.getElementById('rc-month-dialog'))return;
   const d=el('dialog'),bar=el('header'),title=el('h2','OTIF final par mois'),close=el('button','Fermer'),section=el('section');
   d.id='rc-month-dialog';title.id='rc-month-title';d.setAttribute('aria-labelledby',title.id);
   close.type='button';close.onclick=()=>d.close();
   bar.append(title,close);d.append(bar,section);
   section.append(el('p',summary,'rc-diff'),el('p',blocked|| (ok?'Écart en points, calculé avant arrondi à filtres métier identiques.':info+'.')));
   for(const i of [0,1]){
    if(blocked&&i===0)continue;
    const row=el('div','',i?'rc-row active':'rc-row');
    row.append(el('b',label(i?month:prev)),el('strong',valid(i)?pct(rates[i]):'—'),el('small',valid(i)?count.format(finalOK[i])+(finalOK[i]>1?' conformes sur ':' conforme sur ')+count.format(eligible[i])+(eligible[i]>1?' éligibles':' éligible'):'Aucune position éligible'));
    section.append(row);
   }
   const liv=!!document.getElementById('livHost');
   const note=liv?'Livraison prévue. La date de calcul Excel ne garantit pas la clôture du mois.':'Enlèvement. Les jours sans mouvement ne prouvent pas que le mois est incomplet.';
   section.append(el('p',warning||note,warning?'rc-note rc-warning':'rc-note'));
   const history=el('button','Voir l’historique de la sélection →');
   history.type='button';history.onclick=()=>{d.close();if(btn.isConnected)original?.call(btn)};
   if(original)section.append(history);
   document.body.append(d);
   const clear=()=>{d.close();d.remove()};
   window.addEventListener('oi-session-end',clear,{once:true});
   d.addEventListener('close',()=>{window.removeEventListener('oi-session-end',clear);d.remove()},{once:true});
   d.showModal();
  };
 }
 Object.assign(window.OIDaily,{label,compare});
})();

// RC35. Only route history owns these marks, never browser storage.
window.OIViewport=(()=>{
 let revision=0;
 const cancel=()=>{revision++};
 for(const event of ['pointerdown','keydown','wheel','touchstart','oi-session-end'])
  window.addEventListener(event,cancel,{capture:true,passive:true});
 function capture(root){
  if(!root)return null;
  const opened=[];
  root.querySelectorAll('details').forEach((e,i)=>{if(e.open)opened.push(i)});
  return {opened,details:root.querySelectorAll('details').length};
 }
 function go(y=0){window.scrollTo({left:0,top:y,behavior:'instant'})}
 function top(title){
  cancel();go();
  title.tabIndex=-1;
  title.focus({preventScroll:true});
 }
 function restore(root,title,mark,ready,valid){
  const token=++revision;
  // FACTU runs asynchronously and the saved layout is applied on the next frame.
  Promise.resolve(ready).then(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
   if(token!==revision||!valid()||!root?.isConnected)return;
   const details=root.querySelectorAll('details');
   if(mark.panels?.details===details.length)
    details.forEach((e,i)=>{const open=mark.panels.opened.includes(i);if(e.open!==open)e.open=open});

   if(!document.querySelector('dialog[open]')){
    const origin=mark.origin?document.getElementById(mark.origin):null;
    const target=origin?.getClientRects().length?origin:title;
    if(target===title)title.tabIndex=-1;
    target.focus({preventScroll:true});
   }
   go(mark.scroll);
   // Dynamic headers can still anchor the page to another element during paint.
   requestAnimationFrame(()=>{
    if(token===revision&&valid()&&Math.abs(window.scrollY-mark.scroll)>1)go(mark.scroll);
   });
  })));
 }
 return {capture,top,restore};
})();
