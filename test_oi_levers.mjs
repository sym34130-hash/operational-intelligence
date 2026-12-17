import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const marker='// Additive, read-only scenario and temporal observations. No changes to official KPIs.';
const a=fs.readFileSync('site/factu/index.html','utf8'),b=fs.readFileSync('site/liv/dashboard.js','utf8');
const x=a.slice(a.indexOf(marker),a.indexOf('\nOIFactu.start();',a.indexOf(marker))).trim(),y=b.slice(b.indexOf(marker),b.indexOf('\nfunction oiLivStructural',b.indexOf(marker))).trim();
assert.equal(x,y,'Shared functions exact equality');
const c=vm.createContext({});vm.runInContext(x,c);let checks=0;
function ck(expr){assert.ok(vm.runInContext(expr,c),expr);checks++}
for(const expr of [
'oiScenario(0,0,25)===null','oiScenario(100,101,25)===null','oiScenario(100,20,0).simulated===80','oiScenario(100,20,100).simulated===100','oiScenario(10,3,50).avoided===2','oiScenario(10,0,25).gain===0','oiScenario(339355,51446,25).avoided===12862','oiScenario(169395,25125,25).avoided===6281',
"oiWeekMonday('2025-S53')===null && oiWeekMonday('2026-S53')!==null","JSON.stringify(oiWindow(['2020-S52','2021-S03']))===JSON.stringify(['2020-S53','2021-S01','2021-S02'])","oiWindow(['2026-S01','2026-S05']).join(',')==='2026-S02,2026-S03,2026-S04'","oiWindow(['2026-S01','2026-S20']).length===8",
"oiProfile([[100,1],[100,2],[100,3],[100,4]],20,2).profile==='Dégradation progressive'","oiProfile([[100,8],[100,6],[100,3],[100,0]],20,2).profile==='Amélioration observée'","oiProfile([[100,1],[100,0],[100,1],[100,0]],20,2).profile==='Récurrente'","oiProfile([[100,0],[100,0],[100,1],[100,0]],20,2).profile==='Ponctuelle observée'","oiProfile([[100,1],[0,0],[100,0],[100,0]],20,2).profile==='Données insuffisantes'","oiProfile([[100,1],[10,10],[100,0],[100,0]],20,2).profile==='Données insuffisantes'","oiProfile([[100,5],[200,10],[300,15],[400,20]],20,2).profile==='Récurrente'","oiProfile([[100,1],[100,2],[100,3],[100,4]],20,5).profile==='Récurrente'","oiProfile([[100,1],[100,0],[100,0],[100,0],[10,1]],20,2).profile==='Non classée'"])ck(expr);
console.log('PASS shared feature exact equality; TOTAL_LEVERS '+checks);
