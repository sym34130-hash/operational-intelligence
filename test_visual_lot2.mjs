import {readFileSync} from 'node:fs';
function testLot2(html,Params){
 const start=html.indexOf("function oiFocusParams"),end=html.indexOf("function oiCanInspect"),pstart=html.indexOf("function oiPeriodParams"),pend=html.indexOf("async function oiInvestigatePeriod");
 if(start<0||end<=start||pstart<0||pend<=pstart)throw Error('Helper boundaries');
 const f=new Function("URLSearchParams",html.slice(start,end)+html.slice(pstart,pend)+"return {oiFocusParams,oiNetworkFocus,oiPeriodParams};")(Params);
 const tests=[];function ck(n,x){if(!x)throw Error(n);tests.push(n)}
 const base=new Params({view:"network",generation:"g",client:"A",month:"2026-03",date_axis:"delivery",start:"2026-03-01"});
 let n=f.oiFocusParams("sender","X",base,{},()=>true);
 ck("exact dimensions preserve base",n.get("client")==="A"&&n.get("sender")==="X"&&!base.has("sender"));
 ck("unknown key rejected",f.oiFocusParams("client","?",base,{},()=>false)===null);
 n=f.oiFocusParams("networkAgency","B",base,{mode:"initial",dep:"FR47",anomaly:"Motif : Qualité",agency:"C"},()=>true);
 ck("local network scope retained",n.get("dep")==="FR47"&&n.get("agency")==="B"&&n.get("mode")==="initial"&&n.has("anomaly"));
 n=f.oiFocusParams("department","FR33",base,{mode:"initial",dep:"FR47",agency:"C"},()=>true);
 ck("department resets agency only",n.get("dep")==="FR33"&&!n.has("agency")&&n.get("mode")==="initial");
 const d={detail_n:10,detail_ko:3,focus_n:20,focus_ko:6,eligible:100,selected:25};
 ck("department denominator",f.oiNetworkFocus(n,d).n===20&&f.oiNetworkFocus(n,d).k===6);
 ck("agency denominator",f.oiNetworkFocus(new Params({agency:"B"}),d).n===10);
 ck("global denominator",f.oiNetworkFocus(base,d).n===100);
 ck("day incompatible axis blocked",f.oiPeriodParams(base,"2026-03-03","day")===null);
 ck("month conflict blocked",f.oiPeriodParams(base,"2026-04","month")===null);
 ck("month same keeps date scope",f.oiPeriodParams(base,"2026-03","month").get("start")==="2026-03-01");
 ck("day pickup valid",f.oiPeriodParams(new Params({date_axis:"pickup",start:"2026-03-01",end:"2026-03-31"}),"2026-03-03","day").get("end")==="2026-03-03");
 ck("day outside range blocked",f.oiPeriodParams(new Params({date_axis:"pickup",start:"2026-03-01"}),"2026-02-28","day")===null);
 ck("period uses raw counts",html.includes("d.initial_ko!==point.initialKo||d.remaining!==point.remaining"));
 return tests;
}
const checks=testLot2(readFileSync(new URL('./site/factu/index.html',import.meta.url),'utf8'),URLSearchParams);
for(const check of checks)console.log('PASS',check);
console.log('TOTAL',checks.length);
