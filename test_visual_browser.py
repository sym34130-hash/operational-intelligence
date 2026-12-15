#!/usr/bin/env python3
"""Real Chromium UI recipe using synthetic facts and the native Python reference engine.
Does not test XLSB parsing, WebAssembly or authentication. No real dataset, secrets or uploads."""
import json, sys, threading
from datetime import date
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'site/factu'))
from browser_engine import BrowserAPI, DIMENSIONS, summarize
from contextlib import contextmanager

def fixture():
    # 6 eligible, 3 initial KO, 1 neutralized, 2 remaining, 1 pending.
    # January 4 eligible, 2 initial KO, 1 remaining; February 2 eligible, 1 remaining.
    rows=[
      ('P01','2026-01-05',0,0,'À qualifier','Groupe A','Client A','Expéditeur A','FR47','Agence A','D01','Ponctualité Heure'),
      ('P02','2026-01-05',1,0,'','Groupe A','Client A','Expéditeur A','FR47','Agence A','D01',''),
      ('P03','2026-01-12',0,1,'OK','Groupe A','Client A','Expéditeur A','FR33','Agence B','D02','Qualité'),
      ('P04','2026-01-12',1,0,'','Groupe B','Client B','Expéditeur B','FR33','Agence B','D02',''),
      ('P05','2026-02-02',0,0,'OK','Groupe B','Client B','Expéditeur B','FR47','Agence A','D01','Ponctualité Jour'),
      ('P06','2026-02-02',1,0,'','Groupe B','Client B','Expéditeur B','FR47','Agence A','D03',''),
      ('P07','2026-02-02','PENDING',0,'','Groupe B','Client B','Expéditeur B','FR47','Agence A','D03','')]
    facts={}; ko={}; registry={}
    for pid,day,state,neutral,control,group,client,sender,dep,agency,did,motif in rows:
        iso=date.fromisoformat(day).isocalendar();week=f'{iso.year}-S{iso.week:02d}'
        facts[pid]=dict(id=pid,state=state,group=group,client=client,sender=sender,month=day[:7],agency=agency,motif=motif,code='OK' if state==1 else 'RC',date=day,neutral=neutral,control=control,day=int(state==1),hour=int(state==1),week=week,year=day[:4],extra=(week,day,day,dep,did,'Destinataire '+did,'Ville fictive',sender))
        if state==0:
            row=['']*20;row[0]=pid;row[8]=motif;row[9]='Client' if pid=='P03' else 'STEF Agen' if pid=='P05' else '';row[10]='Service fictif' if pid=='P05' else '';row[12]=client
            if pid=='P05':row[15]='Action fictive';row[17]='MT';row[18]='Oui';registry[pid]=(True,'MT','Oui',1)
            ko[pid]=row
    model=dict(facts=facts,ko=ko,registry=registry,action_catalog=[(1,'Action fictive','Oui')],headers=['Position']+['Champ '+str(i) for i in range(1,20)],options={k:sorted({f[k] for f in facts.values()}) for k in DIMENSIONS},source='SYNTHETIQUE.xlsb',raw=7,duplicates=0,last_pickup='2026-02-02',stale_views=[],import_seconds=0,loaded_at='2026-02-03T08:00:00+00:00',generation='synthetic-generation')
    model['network_options']={'anomaly':sorted({'Motif : '+f['motif'] for f in facts.values() if f['state']==0}|{'Code : RC'}),'dep':sorted({f['extra'][3] for f in facts.values()}),'agency':sorted({f['agency'] for f in facts.values()})}
    model['global']=summarize(model,{})
    return model

api=BrowserAPI();api.model=fixture()
assert (api.model['global']['eligible'],api.model['global']['initial_ko'],api.model['global']['remaining'],api.model['global']['pending'])==(6,3,2,1)
ADAPTER="""
const OIFactu={request:async(path)=>{if(path==='/api/progress')return {phase:'ready',generation:'synthetic-generation'};const r=await fetch(path);const d=await r.json();if(!r.ok)throw Error(d.error);return d;},start:async()=>{await metadata();document.body.classList.remove('initial-loading');await refresh();}};
"""
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        path=urlparse(self.path).path
        if path in ('/','/factu/'):
            status,typ,body=200,'text/html; charset=utf-8',(ROOT/'site/factu/index.html').read_bytes()
        elif path=='/factu/session.js': status,typ,body=200,'application/javascript',ADAPTER.encode()
        elif path=='/session_cache.js': status,typ,body=200,'application/javascript',b''
        elif path in ('/api/meta','/api/scope','/api/detail'):
            status,data=api.request(self.path);typ='application/json';body=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
        else:status,typ,body=404,'text/plain',b'not found'
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_port}'
    checks=[]
    def check(name,condition=True):
        assert condition,name
        checks.append(name);print('PASS',name,flush=True)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            ctx=browser.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce')
            page=ctx.new_page();errors=[];external=[]
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.on('request',lambda r: external.append(r.url) if not r.url.startswith(origin+'/') else None)
            def ready():expect(page.locator('body')).not_to_have_class(__import__('re').compile(r'results-unavailable'),timeout=15000)
            def nav(v):page.locator(f'[data-view="{v}"]').click();ready()
            def close():page.locator('#oi-drill-close').click();expect(page.locator('#oi-drill')).not_to_be_visible()
            def drill_ready():expect(page.locator('#oi-drill .mini-metric').first).to_be_visible(timeout=15000)
            page.goto(origin+'/factu/');ready()
            expect(page.locator('#kpis .kpi').filter(has_text='Positions éligibles').locator('b')).to_have_text('6')
            expect(page.locator('#kpis .kpi').filter(has_text='KO restants').locator('b')).to_have_text('2')
            check('Independent synthetic KPI 6 eligible, 2 remaining')
            expect(page.locator('#filterbody')).not_to_be_visible();page.locator('#mobilefilters').click();expect(page.locator('#group')).to_be_visible();page.locator('#mobilefilters').click()
            check('Desktop compact filters')
            expect(page.locator('#responsibilities')).not_to_contain_text('À qualifier')
            check('Duplicate qualification removed')
            page.locator('#rank button').filter(has_text='Client A').click();drill_ready()
            expect(page.locator('#oi-drill-title')).to_have_text('Client A')
            expect(page.locator('#client')).to_have_value('')
            expect(page.locator('#oi-drill .mini-metric').filter(has_text='KO restants ciblés').locator('b')).to_have_text('1')
            check('Client investigation preserves filters and correct remaining count');close()
            page.locator('#motifs button').filter(has_text='Ponctualité Heure').click();drill_ready()
            expect(page.locator('#oi-drill .mini-metric').filter(has_text='KO restants ciblés').locator('b')).to_have_text('1')
            check('Motif drill');close()
            nav('pilot');page.locator('#detailgrid button.analysis-link').filter(has_text='Expéditeur A').first.click();drill_ready();check('Sender drill');close()
            nav('diagnostic');expect(page.locator('#detailgrid')).to_contain_text('Qualifications');check('Diagnostic')
            nav('network');page.locator('.geo-dept[data-code="FR47"]').click();drill_ready()
            expect(page.locator('#dep')).to_have_value('')
            expect(page.locator('#oi-drill .mini-metric').filter(has_text='KO restants ciblés').locator('b')).to_have_text('2')
            check('Map department exploration does not modify global focus');close()
            nav('history');page.get_by_role('combobox',name='Granularité historique').select_option('weeks')
            expect(page.locator('.oi-period-details article:not([hidden]) h2')).to_have_text('Évolution hebdomadaire')
            page.get_by_role('combobox',name='Granularité historique').select_option('days')
            expect(page.locator('.oi-period-details article:not([hidden]) h2')).to_have_text('Évolution quotidienne')
            page.get_by_role('combobox',name='Granularité historique').select_option('months')
            expect(page.locator('.oi-period-details article:not([hidden]) h2')).to_have_text('Évolution mensuelle')
            check('History detail switches by granularity')
            page.locator('#detailgrid').get_by_role('button',name='Explorer la période',exact=True).click()
            expect(page.locator('#oi-drill .mini-metric').filter(has_text='KO restants ciblés')).to_be_visible(timeout=15000)
            check('Period drill agrees with chart');close()
            nav('ko');expect(page.locator('#koCount')).to_contain_text('3 KO');check('KO consultation retains initial positions')
            nav('menu');page.locator('#oi-present').click();expect(page.locator('body')).to_have_class(__import__('re').compile(r'oi-present'))
            expect(page.locator('.filter-shell')).not_to_be_visible();expect(page.locator('#scope')).to_be_visible()
            page.locator('#oi-present').click();expect(page.locator('body')).not_to_have_class(__import__('re').compile(r'oi-present'));check('Presentation reversible, scope visible')
            for width in (1440,1280,390,320):
                page.set_viewport_size({'width':width,'height':900})
                for v in ('menu','pilot','diagnostic','network','history','ko'):
                    nav(v)
                    check(f'No horizontal page overflow {v} {width}px',page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'))
            check('No external network',not external);check('No JS errors',not errors)
            browser.close()
    finally:server.shutdown();server.server_close()
    print('TOTAL',len(checks),flush=True)
if __name__=='__main__':run()
