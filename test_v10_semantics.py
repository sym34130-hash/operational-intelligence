"""Independent synthetic fixture; strict legacy output comparison against V0.9.1."""
import json, sys, tempfile, subprocess, types, itertools, statistics, time
from pathlib import Path
from urllib.parse import urlencode
from synthetic_factu import build
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'site/factu'))
from browser_engine import load_model, summarize, BrowserAPI, parse_ko_context
from factu_views import detail
BASE='be681cb9f331692dd83272194d243f6c14d16033'
def old_module(name,path):
    m=types.ModuleType(name)
    m.__file__=str(ROOT/path)
    exec(compile(subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT),m.__file__,'exec'),m.__dict__)
    return m
old_views=old_module('old_views','site/factu/factu_views.py')
old_engine=old_module('old_engine','site/factu/browser_engine.py')
old_engine.detail=old_views.detail
def clean(d):
    return {k:v for k,v in d.items() if k not in ('compute_ms','recurrence_calendar','sender_matrix','decision','cache_hit','generation')}
def main():
    checks=[]
    def check(name,condition=True):
        assert condition,name
        checks.append(name);print('PASS',name)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'synthetic.xlsb';build(p);m=load_model(p);m['generation']='test-generation'
        check('Independent fixture counts', (summarize(m,{})['eligible'],summarize(m,{})['initial_ko'],summarize(m,{})['remaining'])==(6,3,2))
        scopes=[{}, {'client':'CA | Client A'},{'sender':'EB | Expéditeur B'},{'month':'2026-01'},{'week':'2026-S06'},{'group':'Groupe A'},{'year':'2026'},{'group':'Groupe B','month':'2026-01'}]
        for i,fs in enumerate(scopes):
            for axis in ('client','sender','agency','group'):
                a=old_engine.summarize(m,fs,axis);b=summarize(m,fs,axis)
                check(f'Legacy cockpit/KO equal scope {i} axis {axis}',clean(a)==clean(b))
            for v in ('pilot','diagnostic','history','network'):
                a=old_views.detail(m,fs,v);b=detail(m,fs,v)
                check(f'Legacy {v} equal scope {i}',clean(a)==clean(b))
        for mode,dep,agency,anomaly in itertools.product(('initial','remaining'),('','FR47','FR33'),('','Agence A','Agence B'),('','Motif : Qualité','Code : RC')):
            focus={'mode':mode,'dep':dep,'agency':agency,'anomaly':anomaly,'destination':None}
            network=detail(m,{},'network',mode,anomaly,dep,agency)
            ko=summarize(m,{},ko_context=parse_ko_context(json.dumps(focus),m))
            check(f'Network/KO exact {mode} {dep} {agency} {anomaly}',ko['ko_total']==network['detail_ko'] and ko['eligible']==6 and ko['remaining']==2)
            for dst in network['destinations']:
                focus['destination']=dst[:5]
                ko=summarize(m,{},ko_context=parse_ko_context(json.dumps(focus),m))
                check('Recipient exact tuple '+str(dst[:5]),ko['ko_total']==dst[6])
        h=detail(m,{},'history')['recurrence_calendar']
        check('Exact independent weekly calendar',h=={'weeks':['2026-S02','2026-S03','2026-S06'],'rows':[['DA','Destinataire A',[1,1,0]],['DB','Destinataire B',[0,0,1]]]})
        check('Filtered calendar',detail(m,{'month':'2026-02'},'history')['recurrence_calendar']['rows']==[['DB','Destinataire B',[1]]])
        matrix=detail(m,{},'pilot')['sender_matrix']
        check('Matrix aggregate includes all eligible senders',sum(r[1] for r in matrix)==6 and sum(r[3] for r in matrix)==2)
        check('Zero KO sender retained in filtered matrix',detail(m,{'week':'2026-S03'},'pilot')['sender_matrix'][0][3]==0)
        api=BrowserAPI();api.model=m
        for bad in ('{','[]','{"mode":"remaining"}',json.dumps({'mode':'remaining','dep':'FR999','agency':'','anomaly':'','destination':None})):
            status,_=api.request('/api/scope?'+urlencode({'generation':m['generation'],'ko_context':bad}))
            check('Malformed focus returns 400',status==400)
        # Repeated interleaved timing, tiny synthetic fixture only; no claim about real load.
        samples=[[],[]]
        for i in range(10):
            for j in ([0,1] if i%2==0 else [1,0]):
                f=(old_views.detail,detail)[j]
                t=time.perf_counter()
                for _ in range(50):f(m,{},'history')
                samples[j].append((time.perf_counter()-t)/50)
        print('TIMINGS_NATIVE_SYNTHETIC',json.dumps({'baseline_median_ms':statistics.median(samples[0])*1000,'candidate_median_ms':statistics.median(samples[1])*1000}))
    print('TOTAL',len(checks))
if __name__=='__main__':main()
