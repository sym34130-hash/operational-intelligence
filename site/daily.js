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
  menu:['Cockpit','Vérifiez la période. Ouvrez « À qualifier » pour retrouver les positions dans Excel. Sélectionnez une carte pour comprendre les écarts.'],
  pilot:['Performance','Croisez volume et taux de KO restants. Consultez le classement des expéditeurs pour situer leur contribution.'],
  dist:['Performance','Repérez les voyages qui cumulent un volume et un taux de KO élevés. Ouvrez leur détail avant de contacter une agence.'],
  diagnostic:['Diagnostic','Partez du motif, puis vérifiez les responsabilités et les actions enregistrées. Un motif seul ne désigne aucun responsable.'],
  diag:['Diagnostic','Consultez les responsabilités appliquées, puis les actions. Les codes AQ permettent de retrouver les anomalies par expéditeur.'],
  network:['QS réseau','Vérifiez la mesure indiquée sur la carte, puis choisissez un département et une agence pour examiner les destinataires.'],
  net:['QS réseau','La couleur mesure le nombre de KO initiaux des départements expéditeurs. Sélectionnez un département puis comparez les agences en volume et en taux.'],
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
   ['KO initiaux','Positions en écart avant neutralisation.'],
   ['KO restants','KO initiaux après retrait des positions neutralisées. Une position qualifiée peut rester en écart.'],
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
