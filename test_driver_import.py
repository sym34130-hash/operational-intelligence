#!/usr/bin/env python3
"""Driver XLSX reader and UI regression; synthetic by default, local-only real file optional."""
import argparse, base64, hashlib, json, re, tempfile, zipfile
from pathlib import Path
from xml.sax.saxutils import escape
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--html',type=Path,default=ROOT/'site/driver/index.html')
p.add_argument('--local-workbook',type=Path)
p.add_argument('--reference',type=Path)
p.add_argument('--system-chromium')
a=p.parse_args()
html=a.html.read_text(encoding='utf-8')
schema=json.loads(re.search(r'const SCHEMA = (\{[^\n]+\});',html).group(1))
ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
pkg='http://schemas.openxmlformats.org/package/2006/relationships'
checks=[]
def ck(name,ok):
 assert ok,name
 checks.append(name);print('PASS',name,flush=True)
def fixture(path,records):
 # Only the required classic fields, no actual names or trips.
 fields={k:v for k,v in schema.items() if not k.startswith('RHD_') and k!='BJ'}
 def row(n,vals):
  return '<row r="%d">'%n+''.join(f'<c r="{k}{n}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>' for k,v in vals.items())+'</row>'
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('xl/workbook.xml',f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="BDD" sheetId="1" r:id="rId1"/></sheets></workbook>')
  z.writestr('xl/_rels/workbook.xml.rels',f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
  z.writestr('xl/worksheets/sheet1.xml',f'<worksheet xmlns="{ns}"><sheetData>'+row(1,fields)+''.join(row(i+2,r) for i,r in enumerate(records))+'</sheetData></worksheet>')
def payload(path):
 return {'name':path.name,'bytes':base64.b64encode(path.read_bytes()).decode()}
READ="""async x=>{const f=new File([Uint8Array.from(atob(x.bytes),c=>c.charCodeAt(0))],x.name);try{const d=await readWorkbook(f);return {ok:true,n:d.rows.length,keys:new Set(d.rows.map(r=>r.key)).size,rows:d.rows.map(r=>[r.key,r.timestamp,r.day,r.values.F,r.values.G]),plan:d.plan.kind,trips:d.tripTotals.kind,order:[...d.rows].sort(compareDebriefNewest).map(r=>r.key)}}catch(e){return {ok:false,error:String(e.message)}}}"""
IMPORT="""async x=>{const f=new File([Uint8Array.from(atob(x.bytes),c=>c.charCodeAt(0))],x.name);await importFile(f);return {loaded:state.loaded,n:state.rows.length,keys:new Set(state.rows.map(r=>r.key)).size,affected:dailyData(state.rows).affected,failed:lastImportFailure,active:filterRows().length}}"""
with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
 kw={'headless':True,'args':['--no-sandbox']} if a.system_chromium else {'headless':True}
 if a.system_chromium:kw['executable_path']=a.system_chromium
 browser=pw.chromium.launch(**kw);page=browser.new_page(viewport={'width':1440,'height':1000})
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 # Serve exact checked-in HTML through Playwright routing: no server or data transfer.
 page.route('https://driver-recipe.invalid/**',lambda route:route.fulfill(status=200,content_type='text/html',body=html) if route.request.url=='https://driver-recipe.invalid/' else route.abort())
 page.goto('https://driver-recipe.invalid/');page.wait_for_function("typeof readWorkbook==='function' && !document.getElementById('file').disabled")
 if a.local_workbook:
  assert a.reference
  ref=json.loads(a.reference.read_text());before=hashlib.sha256(a.local_workbook.read_bytes()).hexdigest()
  ck('source fingerprint',before==ref['sha256'])
  result=page.evaluate(READ,payload(a.local_workbook));ck('real XLSX accepted',result['ok'])
  ck('all real rows and keys',result['n']==result['keys']==ref['count'])
  ck('exact row timestamps, dates and identities',result['rows']==ref['rows'])
  ck('chronological sort including ties',result['order']==ref['order'])
  result=page.evaluate(IMPORT,payload(a.local_workbook));ck('real UI import',result['loaded'] and not result['failed'] and result['n']==ref['count'] and result['keys']==ref['count'])
  ck('latest day complete',result['active']==ref['latest_day_count'])
  ck('source unchanged',before==hashlib.sha256(a.local_workbook.read_bytes()).hexdigest())
 else:
  td=Path(td)
  records=[{'E':'46000','F':'T1','G':'A','H':'Non'},{'E':'46000','F':'T2','G':'B','H':'Non'},{'E':'46000','F':'T1','G':'A','H':'Oui'},{'E':'46001.5','F':'T3','G':'C','H':'Oui'},{'E':'45999','F':'T4','G':'D','H':'Oui'}]
  good=td/'good.xlsx';fixture(good,records)
  result=page.evaluate(READ,payload(good));ck('same timestamp and distinct answers accepted',result['ok'] and result['n']==result['keys']==5)
  ck('original timestamps retained', [r[1] for r in result['rows']]==['46000','46000','46000','46001.5','45999'])
  ck('chronological sort independent from identity',result['order']==['5','2','3','4','6'])
  res=page.evaluate(IMPORT,payload(good));ck('full UI import, affected count not collapsed',res['loaded'] and res['n']==5 and res['affected']==2 and res['active']==1)
  bad=td/'duplicate.xlsx';fixture(bad,records+[dict(records[0],E='46000.0')]);res=page.evaluate(READ,payload(bad));ck('identical response rejected with both rows',not res['ok'] and 'lignes 2 et 7' in res['error'])
  res=page.evaluate(IMPORT,payload(bad));ck('rejected duplicate retains previous data',res['loaded'] and res['n']==5 and res['affected']==2 and 'doublon' in res['failed'])
  for label,record,err in [('invalid timestamp',dict(records[0],E='invalid'),'Horodateur Excel invalide'),('missing timestamp',dict(records[0],E=''),'Réponse sans horodateur'),('pickup contradiction',dict(records[0],AK='Non',AL='Oui'),'Ramasse contradictoire')]:
   bad=td/(label+'.xlsx');fixture(bad,[record]);res=page.evaluate(READ,payload(bad));ck(label,not res['ok'] and err in res['error'])
  # Reimport same valid file; never accumulate responses.
  res=page.evaluate(IMPORT,payload(good));ck('valid reimport does not duplicate rows',res['loaded'] and res['n']==5 and res['keys']==5 and not res['failed'])
 ck('no browser page errors',not errors)
 browser.close()
print('TOTAL_DRIVER',len(checks),flush=True)
