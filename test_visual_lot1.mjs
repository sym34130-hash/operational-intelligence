import {readFileSync} from 'node:fs';
function runLot1Checks(html){
 const checks=[];function check(name,condition){if(!condition)throw Error(name);checks.push(name)}
 const start=html.indexOf('function oiResponsibilitySummary(d)');
 const end=html.indexOf('function enhanceDiagnostic(g,d)',start);
 check('Lot 1 helper boundaries',start>=0&&end>start);
 const source=html.slice(start,end);
 const create=(tag,text='')=>({tag,text,children:[],hidden:false,append(...nodes){for(const node of nodes){if(node.parent)node.parent.children=node.parent.children.filter(x=>x!==node);this.children.push(node);node.parent=this}}});
 const byHeading=(grid,title)=>grid.children.find(x=>x.title===title);
 const f=new Function('pct','byHeading','el',source+'return {oiResponsibilitySummary,oiNetworkMetrics,oiGroupHistoryTables};')(n=>n+'%',byHeading,create);
 const r=(responsibilities,to_qualify,incoherent)=>f.oiResponsibilitySummary({responsibilities,to_qualify,incoherent});
 check('Exact qualification duplicates removed; other categories kept',JSON.stringify(r({'À qualifier':4,'INCOHÉRENT':2,'STEF Agen':3,Client:1},4,2).items)===JSON.stringify([['STEF Agen',3],['Client',1]]));
 check('Discrepancy retained',r({'À qualifier':5,Client:1},4,0).items.length===2);
 check('Unqualified only',r({'À qualifier':4},4,0).empty==='Aucun KO qualifié.');
 check('Empty scope',r({},0,0).items.length===0);
 const d={selected:10,remaining:10,eligible:100,focus_n:20,focus_ko:4};
 const n=(options,overrides={})=>f.oiNetworkMetrics({...d,...overrides},{mode:'remaining',...options});
 check('Global duplicate removed',n({}).length===1);
 check('Anomaly retained',n({anomaly:'A'}).length===2);
 check('Department details retained',n({dep:'FR47'}).length===3);
 check('Initial mode retained',n({mode:'initial'}).length===2);
 check('Zero denominator',n({},{eligible:0})[0][1]==='—');
 check('Different count retained',n({},{selected:8}).length===2);
 const g=create('grid'),chart=create('chart'),p=['hebdomadaire','mensuelle','quotidienne'].map(k=>({...create('article'),title:'Évolution '+k}));
 g.append(chart,...p);
 const sel={value:'months',addEventListener(event,fn){this.update=fn}};
 f.oiGroupHistoryTables(g,chart,sel);
 check('Three original tables retained in one details container',g.children.length===1&&chart.children[0].children.length===4&&p.every(x=>x.parent===chart.children[0]));
 check('Monthly table selected initially',p[0].hidden&&!p[1].hidden&&p[2].hidden);
 sel.value='weeks';sel.update();check('Weekly table selected',!p[0].hidden&&p[1].hidden&&p[2].hidden);
 sel.value='days';sel.update();check('Daily table selected',p[0].hidden&&p[1].hidden&&!p[2].hidden);
 const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);check('Unique static HTML IDs',new Set(ids).size===ids.length);
 const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];for(const m of scripts)new Function(m[1]);check('Inline JS compiles',scripts.length===1);
 return checks;
}
const checks=runLot1Checks(readFileSync(new URL('./site/factu/index.html',import.meta.url),'utf8'));
for(const check of checks)console.log('PASS',check);
console.log('TOTAL',checks.length);
