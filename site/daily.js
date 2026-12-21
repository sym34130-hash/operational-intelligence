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

// RC36. These shortcuts reuse the existing filtered figures and register actions.
(()=>{
 'use strict';
 const num=new Intl.NumberFormat('fr-FR'),pct=new Intl.NumberFormat('fr-FR',{minimumFractionDigits:2,maximumFractionDigits:2});
 const count=n=>num.format(n), rate=(n,d)=>d?pct.format(100*n/d)+' %':'—';
 function el(tag,cls='',text=''){
  const node=document.createElement(tag);node.className=cls;node.textContent=text;
  if(tag==='button')node.type='button';
  return node;
 }
 function detail(origin,title){
  const old=document.getElementById('rc36-detail');
  if(old)return;
  const dialog=el('dialog'),head=el('div','rc36-header'),close=el('button','rc36-close','Fermer'),body=el('div','rc36-body');
  dialog.id='rc36-detail';
  const h=el('h2','',title);h.id='rc36-title';
  dialog.setAttribute('aria-labelledby',h.id);
  head.append(h,close);dialog.append(head,body);document.body.append(dialog);
  function clean(){dialog.close();dialog.remove()}
  window.addEventListener('oi-session-end',clean,{once:true});
  dialog.addEventListener('close',()=>{
   window.removeEventListener('oi-session-end',clean);dialog.remove();
   if(origin.isConnected&&document.activeElement===document.body)origin.focus({preventScroll:true});
  },{once:true});
  dialog.addEventListener('keydown',e=>{
   if(e.key!=='Tab')return;
   const buttons=dialog.querySelectorAll('button:enabled');
   const first=buttons[0],last=buttons[buttons.length-1];
   if(e.shiftKey?document.activeElement===first:document.activeElement===last){
    e.preventDefault();(e.shiftKey?last:first).focus();
   }
  });
  close.onclick=()=>dialog.close();
  dialog.showModal();close.focus({preventScroll:true});
  return {body,dialog};
 }
 function setCard(b,key,label,value,caption){
  b.dataset.info=key;
  b.replaceChildren(el('small','',label),el('strong','',value),el('span','',caption));
  return b;
 }
 function cockpit(config){
  const {liv,exec=false,eligible,initialKO,remaining,neutral,queue,leaders,local,invalid}=config;
  if(!eligible)return;
  const root=document.querySelector(exec?'#content':liv?'.liv-attention':'#priorityline');
  const scores=document.querySelector(liv?'.cockpit-kpis':'#kpis');
  const head=exec?el('div','day-heading'):root?.querySelector('.day-heading');
  if(!head||(!exec&&!scores))return;
  const period=head.querySelector('.day-range')?.textContent||document.getElementById('jumpPeriod')?.textContent||'';
  const trend=config.trend||root.querySelector(liv?'#attentionTrend':'.oi-brief-grid > button');
  const q=exec?el('button'):head.querySelector(liv?'#openUnqualified':'.day-primary');
  let lead=exec?null:root.querySelector('.day-lead');
  const band=el('div');band.id='rc36';band.setAttribute('role','group');band.setAttribute('aria-label','Indicateurs et accès aux détails');
  const noData=invalid?'À vérifier':'Aucun KO';
  const otif=setCard(el('button'),'otif','OTIF final',invalid?'Non valide':rate(eligible-remaining,eligible),count(eligible)+(eligible===1?' position éligible':' positions éligibles'));
  otif.setAttribute('aria-haspopup','dialog');
  otif.onclick=()=>{
   const pane=detail(otif,'Détail de l’OTIF final');if(!pane)return;
   const box=pane.body;
   box.dataset.detail='calculation';
   box.append(el('p','rc36-intro',[liv?'Livraison prévue':'',period].filter(Boolean).join(' · ')));
   if(invalid){box.append(el('p','','OTIF non valide. Vérifiez les qualifications dans Excel.'));return}
   const group=el('dl');
   for(const [label,value] of [
    ['Positions éligibles',count(eligible)],['KO avant neutralisation',count(initialKO)],['Neutralisations',count(neutral)],
    ['KO après neutralisation',count(remaining)],['Positions conformes',count(eligible-remaining)],['OTIF final',rate(eligible-remaining,eligible)]
   ])group.append(el('dt','',label),el('dd','',value));
   box.append(group,el('p','rc36-note',count(eligible-remaining)+(eligible-remaining===1?' position conforme sur ':' positions conformes sur ')+count(eligible)+(eligible===1?' éligible':' éligibles')+', après neutralisation.'));
  };
  if(trend){
   trend.dataset.info='trend';
   const label=trend.querySelector('small');
   if(label&&trend.classList.contains('rc-compare')){
    const name=label.textContent.replace(/^OTIF final · /,'');
    label.textContent='Évolution · '+name;
    trend.setAttribute('aria-label','Évolution de l’OTIF final · '+name+' · '+trend.querySelector('strong').textContent+' · '+trend.querySelector('span').textContent);
   }
  }
  const task=q||el('button');
  if(exec)task.onclick=config.openQueue;
  task.dataset.info='queue';
  task.replaceChildren(el('small','','Positions à qualifier'),el('strong','queue-count',count(queue)),el('span','',queue?'Voir les positions':'Aucune position'));
  task.disabled=!queue;
  head.querySelector('.day-done')?.remove();
  if(exec&&config.motif?.ko&&!invalid){
   const {ko,tie,name}=config.motif;
   lead=el('button','day-lead');
   lead.append(el('span','',tie?'Motif en tête ex æquo':'Motif le plus fréquent'),el('strong','',name),el('span','',count(ko)+(ko===1?' KO initial':' KO initiaux')+' sur '+count(initialKO)));
   lead.onclick=config.openMotif;
  }
  if(lead){
   lead.dataset.info='motif';lead.querySelector('b')?.remove();
   const label=lead.firstElementChild,volume=lead.lastElementChild;
   if(label.textContent==='Motif le plus fréquent')label.textContent='Premier motif';
   // Same text and count, two visual levels within the existing button.
   const m=volume.textContent.match(/^(.*? KO(?: initiaux?| restants?)?)( sur .*)$/);
   if(m)volume.replaceChildren(el('b','rc37-count',m[1]),el('span','rc37-context',m[2]));
  }
  else{
   lead=setCard(el('button'),'motif','Premier motif',noData,invalid?'Données incohérentes':'Sur la sélection');
   lead.disabled=true;
  }
  const top=leaders[0],localKO=local?.ko||0;
  const family=liv?'KO initiaux':'KO restants';
  const title=liv?'Agence en tête hors Agen':'Agence en tête';
  const emptyAgency=liv&&config.networkN===0?'Hors sélection':noData;
  const agency=setCard(el('button'),'agency',title+(leaders.length>1?' · ex æquo':''),top?top.code+' · '+count(top.ko)+' KO':emptyAgency,
   liv?(local?.n?'Agen (local) · '+count(localKO)+' KO':'Agen hors sélection'):(top?'Après neutralisation':'Sur la sélection'));
  if(liv){
   const line=agency.lastElementChild;
   line.classList.add('rc37-local');
   if(local?.n)line.replaceChildren(el('span','','Agen (local) · '),el('b','',count(localKO)+' KO'));
  }
  agency.setAttribute('aria-haspopup','dialog');
  agency.disabled=!top&&!localKO;
  agency.setAttribute('aria-label','Agence en tête · '+family+' · '+Array.from(agency.children,e=>e.textContent).join(' · '));
  agency.onclick=()=>{
   const pane=detail(agency,'Agences avec le plus de KO');if(!pane)return;
   const {body,dialog}=pane;
   body.append(el('p','rc36-intro',family+(period?' · '+period:'')));
   function item(a,local=false){
    const row=el('button','rc36-entry');row.dataset.agencyCode=a.code;
    row.append(el('strong','',local?'Agen ('+a.code+')':'Agence '+a.code),el('b','',count(a.ko)+' KO'),
     el('small','',count(a.n)+(a.n===1?' position':' positions')+' · '+rate(a.ko,a.n)+' de KO'),el('span','',a.ko?'Voir les KO →':'Aucun KO'));
    row.disabled=!a.ko;
    row.onclick=()=>{if(!agency.isConnected)return;dialog.close();config.openAgency(a.code)};
    body.append(row);
   }
   body.append(el('h3','',(liv?'Réseau hors Agen':'Toutes zones de la sélection')+(leaders.length>1?' · '+count(leaders.length)+' ex æquo':'')));
   if(!leaders.length)body.append(el('p','',liv&&config.networkN===0?'Le réseau hors Agen est absent de la sélection.':'Aucun KO dans cette sélection.'));
   for(const a of leaders)item(a);
   if(liv){
    body.append(el('h3','','Prestation locale'));
    if(local?.n)item(local,true);else body.append(el('p','','Agen est hors de cette sélection.'));
   }
  };
  band.append(otif);if(trend)band.append(trend);band.append(task,lead,agency);
  for(const b of band.children)if(!b.id)b.id='rc36-'+b.dataset.info;
  head.classList.add('rc36-heading');head.append(band);
  if(exec)root.prepend(head);
  else if(liv)scores.before(head);
  else scores.prepend(head);
 }
 window.OIDaily.cockpit=cockpit;
 const style=document.createElement('style');style.textContent=`
/* Dashboard with five primary actions and supporting figures. */
#kpis:has(>.rc36-heading),#livHost .cockpit-stage:has(.rc36-heading){padding:0 0 11px!important;overflow:visible!important;border-radius:16px;background:linear-gradient(112deg,#102f3c,#144c4a)!important}
#kpis>.rc36-heading,#livHost .rc36-heading{grid-column:1/-1;min-width:0;width:100%;margin:0;display:flex;flex-flow:row wrap;align-items:center;gap:7px 10px;padding:12px 14px 0;color:#e4f2f1;box-sizing:border-box}
#livHost #content>.rc36-heading{background:linear-gradient(112deg,#102f3c,#144c4a);margin:8px 0 14px;padding-bottom:12px;border-radius:15px}
#kpis .rc36-heading h2,#livHost .rc36-heading h2{color:#fff;font:700 16px/1.3 system-ui;margin:0;letter-spacing:-.25px}
.rc36-heading .day-range{font:600 13px/1.3 system-ui;color:#d4ede9!important}
.rc36-heading .day-period{margin:0;min-height:28px;padding:4px 10px;background:#ffffff0b!important;border:1px solid #67908e!important;color:#fff!important;font:600 12px/1.35 system-ui;border-radius:8px;cursor:pointer}
.rc36-heading .day-period:hover{background:#245861!important}
#livHost .rc36-heading .queue{margin:0 0 0 auto;width:auto;max-width:100%}
#livHost .rc36-heading #openPending:disabled{background:transparent;color:#d5eeea;opacity:1;border:0}
#rc36{display:grid;grid-template-columns:1fr 1.24fr .93fr 1.25fr 1.23fr;gap:8px;flex-basis:100%;min-width:0;margin:3px 0 11px}
#rc36>button[data-info],#livHost #rc36>button[data-info]{
 position:relative;display:flex;align-items:flex-start;justify-content:center;flex-flow:column nowrap;text-align:left;gap:5px;min-width:0;min-height:120px;height:auto;width:100%;margin:0;padding:13px 13px;
 background:#ffffff0d;color:white;border:1px solid #ffffff3b;border-radius:11px;box-shadow:none;white-space:normal;overflow:visible;letter-spacing:normal;line-height:1.28;text-transform:none;cursor:pointer;opacity:1;transform:none;
}
#rc36>button[data-info]:enabled::after{content:'';position:absolute;inset:15px 12px auto auto;transform:rotate(45deg);width:6px;height:6px;border:solid #d2ede6;border-width:2px 2px 0 0;background:none}
#rc36>button[data-info]:hover:enabled,#livHost #rc36>button[data-info]:hover:enabled{background:#ffffff1a;border-color:#95d3c7}
#rc36>button[data-info]:disabled{cursor:default!important}
#rc36>button[data-info]>*,#livHost #rc36>button[data-info]>*{display:block;margin:0;padding:0;max-width:100%;min-width:0;width:auto;overflow:visible;white-space:normal;text-overflow:clip;overflow-wrap:anywhere;letter-spacing:normal;color:#d7eae9;font:500 12px/1.35 system-ui}
#rc36>button[data-info]>:first-child,#livHost #rc36>button[data-info]>:first-child{color:#e6f4f3;font:650 13px/1.28 system-ui;letter-spacing:.01em;padding-right:10px}
#rc36>button[data-info]>strong,#livHost #rc36>button[data-info]>strong{color:#fff;font:730 clamp(21px,1.9vw,31px)/1.16 system-ui;letter-spacing:-.035em;font-variant-numeric:tabular-nums}
#rc36>button[data-info=otif]>strong,#livHost #rc36>button[data-info=otif]>strong{color:#acfae5;font-size:clamp(26px,2.4vw,36px)}
#rc36>button[data-info=queue]>strong,#livHost #rc36>button[data-info=queue]>strong{color:#ffdc9b;font-size:clamp(25px,2.2vw,34px)}
#rc36>button[data-info=motif]>strong,#livHost #rc36>button[data-info=motif]>strong,#rc36>button[data-info=agency]>strong,#livHost #rc36>button[data-info=agency]>strong,#rc36>button.rc-none[data-info]>strong,#livHost #rc36>button.rc-none[data-info]>strong{font-size:clamp(18px,1.4vw,24px)}
#rc36>button.negative[data-info]>strong,#livHost #rc36>button.negative[data-info]>strong{color:#ffc0b4}
#rc36>button.positive[data-info]>strong,#livHost #rc36>button.positive[data-info]>strong{color:#acfae5}
#rc36>button[data-info=agency]>span,#livHost #rc36>button[data-info=agency]>span{color:#e5f3f1;font-weight:650}
#rc36>button[data-info]:focus-visible,.rc36-heading button:focus-visible,#livHost #rc36>button[data-info]:focus-visible{outline:3px solid #c6fff0!important;outline-offset:2px!important}
body #kpis:has(>.rc36-heading),#livHost .rc36-heading+.cockpit-kpis{grid-template-columns:repeat(4,minmax(0,1fr))!important;gap:0!important;grid-auto-rows:auto;grid-template-rows:auto!important}
body #kpis:has(>.rc36-heading)>.kpi,#livHost .rc36-heading+.cockpit-kpis>.kpi{padding:5px 15px!important;min-height:0!important;height:auto;align-items:baseline;display:flex;flex-wrap:wrap;flex-direction:row;align-content:center;justify-content:flex-start;border:0!important;margin:0!important;gap:2px 7px;text-align:left;background:transparent;overflow:visible}
#livHost .rc36-heading+.cockpit-kpis .hero-copy{display:contents}
body #kpis:has(>.rc36-heading)>.kpi b,#livHost .rc36-heading+.cockpit-kpis .kpi .number{font:700 16px/1.25 system-ui!important;letter-spacing:normal!important;margin:0!important;color:#fff}
body #kpis:has(>.rc36-heading)>.kpi .label,#livHost .rc36-heading+.cockpit-kpis .kpi .label{font:600 12px/1.35 system-ui;text-transform:none;color:#d9eeec;letter-spacing:0}
body #kpis:has(>.rc36-heading)>.kpi small,#livHost .rc36-heading+.cockpit-kpis .kpi :is(.hero-denom,.small){font:500 11.5px/1.36 system-ui;color:#d3e6e5!important}
#kpis:has(>.rc36-heading)>.kpi .oi-jump{margin:0;padding:0 5px}
#priorityline .oi-brief-grid:has(>button:only-child),#priorityline .oi-brief-grid:has(>button:nth-child(2):last-child),#livHost .liv-attention-grid:has(>button:nth-child(2):last-child){grid-template-columns:repeat(2,minmax(0,1fr))}
#rc36-detail{box-sizing:border-box;width:min(460px,94vw);max-width:94vw;max-height:88dvh;margin:auto;padding:0;border:1px solid #b2c7cb;border-radius:16px;color:#143442;background:white;box-shadow:0 16px 70px #112c3940;overflow:auto;overscroll-behavior:contain}
#rc36-detail::backdrop{background:#0b223997}
#rc36-detail .rc36-header{display:flex;position:sticky;top:0;align-items:center;justify-content:space-between;gap:7px;background:#ecf5f4;padding:14px 16px}
#rc36-detail h2{font:700 18px/1.3 system-ui;color:#123442;letter-spacing:-.28px;margin:0}
#rc36-detail button{background:white;border:1px solid #b4cbd0;border-radius:9px;min-height:36px;padding:8px 11px;color:#0b484c;font:650 13px/1.35 system-ui;cursor:pointer;white-space:normal}
#rc36-detail button:hover{background:#eef9f8}
#rc36-detail button:focus-visible{outline:3px solid #007467;outline-offset:2px}
#rc36-detail .rc36-body{padding:16px}
#rc36-detail p,#rc36-detail dt,#rc36-detail dd{margin:0;color:#385664;font:500 14px/1.4 system-ui}
#rc36-detail dl{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:1px 0;font-variant-numeric:tabular-nums;margin:14px 0}
#rc36-detail :is(dt,dd){padding:9px 11px;background:#f3f7f8}
#rc36-detail dd{text-align:right;font-weight:730;color:#0f3443}
#rc36-detail dl>:nth-last-child(-n+2){color:#005747;background:#e2f5ee;font-weight:750}
#rc36-detail h3{margin:16px 0 6px;font:700 15px/1.4 system-ui;color:#143442}
#rc36-detail .rc36-entry{width:100%;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px;text-align:left;margin-bottom:8px}
#rc36-detail .rc36-entry strong{font:720 16px/1.3 system-ui;overflow-wrap:anywhere}
#rc36-detail .rc36-entry b{font:730 16px/1.3 system-ui;color:#006658;text-align:right}
#rc36-detail .rc36-entry small{font:500 13px/1.4 system-ui;color:#3e5962}
#rc36-detail .rc36-entry span{text-align:right}
@media(max-width:1110px){
 #rc36{grid-template-columns:repeat(6,minmax(0,1fr));gap:7px}
 #rc36>button[data-info],#livHost #rc36>button[data-info]{grid-column:span 2;min-height:98px;padding:10px 12px}
 #rc36>button:is([data-info=motif],[data-info=agency]){grid-column:span 3!important}
 body #kpis:has(>.rc36-heading),#livHost .rc36-heading+.cockpit-kpis{grid-template-columns:repeat(2,minmax(0,1fr))!important}
}
@media(max-width:690px){
 #kpis>.rc36-heading,#livHost .rc36-heading{padding:8px 8px 0;gap:4px 8px}
 #rc36{grid-template-columns:repeat(2,minmax(0,1fr));gap:5px;margin-bottom:6px}
 #rc36>button[data-info],#livHost #rc36>button[data-info]{min-height:68px;grid-column:span 1!important;padding:7px 8px;gap:3px}
 #rc36>button:is([data-info=motif],[data-info=agency]){grid-column:span 1!important}
 #rc36>button[data-info=queue],#livHost #rc36>button[data-info=queue]{grid-column:1/-1!important;display:flex;flex-direction:row;justify-content:space-between;align-items:center;flex-wrap:wrap;min-height:42px;padding-right:25px;gap:3px 6px}
 #rc36>button[data-info]>:first-child,#livHost #rc36>button[data-info]>:first-child{font-size:12px}
 #rc36>button[data-info]>strong,#livHost #rc36>button[data-info]>strong{font-size:17px}
 #rc36>button[data-info=otif]>strong,#livHost #rc36>button[data-info=otif]>strong{font-size:23px}
 #rc36>button[data-info=queue]>strong,#livHost #rc36>button[data-info=queue]>strong{font-size:20px}
 #rc36>button[data-info]:enabled::after{top:12px;right:9px;width:5px;height:5px}
 body #kpis:has(>.rc36-heading)>.kpi,#livHost .rc36-heading+.cockpit-kpis>.kpi{padding:4px 9px!important}
 #priorityline .oi-brief-grid:has(>button:nth-child(2):last-child),#livHost .liv-attention-grid:has(>button:nth-child(2):last-child){grid-template-columns:1fr}
}

/* RC37: clearer reading hierarchy, existing cockpit actions unchanged. */
#rc36>button[data-info],#livHost #rc36>button[data-info]{justify-content:flex-start;gap:6px;min-height:126px;padding:12px 12px 11px;background:#ffffff0f}
#rc36>button[data-info]>:first-child,#livHost #rc36>button[data-info]>:first-child{font-size:13px;font-weight:720;min-height:17px}
#rc36>button[data-info=queue],#livHost #rc36>button[data-info=queue]{border-color:#e8c183;background:#ffd68b16}
#rc36>button[data-info=queue]>strong,#livHost #rc36>button[data-info=queue]>strong{font-size:clamp(28px,2.4vw,36px)}
#rc36>button[data-info=motif]>strong,#livHost #rc36>button[data-info=motif]>strong{font-size:clamp(16px,1.3vw,20px);line-height:1.2}
#rc36 .rc37-count,#livHost #rc36 .rc37-count{display:block;color:white;font:730 clamp(19px,1.55vw,25px)/1.2 system-ui;letter-spacing:-.025em;margin:0}
#rc36 .rc37-context,#livHost #rc36 .rc37-context{display:block;font:500 11px/1.3 system-ui;color:#d7eae9;margin:1px 0 0}
#rc36>button[data-info=agency]>strong,#livHost #rc36>button[data-info=agency]>strong{font-size:clamp(18px,1.4vw,24px)}
#livHost #rc36>button[data-info=agency]>.rc37-local{display:flex;flex-flow:row wrap;align-items:baseline;column-gap:5px;width:100%;margin-top:0;border-top:1px solid #ffffff35;padding-top:5px}
#livHost #rc36 .rc37-local>span{font:650 12px/1.3 system-ui;color:#e5f3f1}
#livHost #rc36 .rc37-local>b{font:730 clamp(18px,1.4vw,24px)/1.2 system-ui;color:white;margin:0}
body #kpis:has(>.rc36-heading)>.kpi b,#livHost .rc36-heading+.cockpit-kpis .kpi .number{font-size:14px!important;font-weight:650!important;color:#d9eeec}
@media(max-width:1110px){
 #rc36>button[data-info],#livHost #rc36>button[data-info]{min-height:96px;padding:9px 10px}
}
@media(max-width:690px){
 #rc36>button[data-info],#livHost #rc36>button[data-info]{min-height:69px;padding:6px 8px;gap:3px}
 #rc36>button[data-info]>:first-child,#livHost #rc36>button[data-info]>:first-child{font-size:12px;min-height:0}
 #rc36>button[data-info=queue],#livHost #rc36>button[data-info=queue]{min-height:42px;padding-right:24px;align-items:center}
 #rc36>button[data-info=queue]>strong,#livHost #rc36>button[data-info=queue]>strong{font-size:23px}
 #kpis .rc36-heading h2,#livHost .rc36-heading h2{font-size:14px}
 .rc36-heading .day-range{font-size:11.5px}
 .rc36-heading .day-period{font-size:11px;padding:3px 7px;min-height:25px}
 #rc36 .rc37-context,#livHost #rc36 .rc37-context{font-size:10px}
 #livHost #rc36 .rc37-local>b{font-size:17px}
}

`;
 document.head.append(style);
})();
