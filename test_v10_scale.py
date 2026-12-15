"""V1.0 native CPU benchmark at synthetic production-scale; no real data.
Reference: exact deployed V1.0 code; previous semantic comparison helpers reused.
Not a browser, memory or XLSB import benchmark."""
import copy, datetime as dt, json, statistics, tempfile, time
from pathlib import Path
from test_v10_semantics import old_views, old_engine, detail, summarize, clean, load_model, build, parse_ko_context
N=350_000
def model():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'sample.xlsb';build(p);seed=load_model(p)
    template={}
    for k,f in seed['facts'].items():
        t='pending' if f['state']=='PENDING' else 'ok' if f['state']==1 else 'neutral' if f['neutral'] else 'ko'
        template.setdefault(t,(f,seed['ko'].get(k),seed['registry'].get(k)))
    m={**seed,'facts':{},'ko':{},'registry':{},'global':{'incoherent':0}}
    days=[dt.date(2026,1,1)+dt.timedelta(days=i) for i in range(168)]
    dates=[(d.isoformat(),d.strftime('%Y-%m'),f'{d.isocalendar().year}-S{d.isocalendar().week:02d}',str(d.year)) for d in days]
    for i in range(N):
        t='pending' if i%50==0 else 'neutral' if i%101==0 else 'ko' if i%5==0 else 'ok'
        a,row,reg=template[t];f=a.copy()
        p=f'SYN-{i:07d}';day,month,week,year=dates[i%168]
        sender=f'E{i%233:03d} | Expéditeur fictif {i%233}'
        agency=f'Agence fictive {i%29}'
        dep=f'FR{1+i%19:02d}';did=f'D{i%4001:04d}';dname=f'Destinataire fictif {i%4001}';city=f'Ville fictive {i%71}'
        f.update(id=p,date=day,month=month,week=week,year=year,sender=sender,agency=agency,client=f'C{i%307:03d} | Client fictif {i%307}',group=f'Groupe fictif {i%23}',extra=(week,day,day,dep,did,dname,city,sender))
        m['facts'][p]=f
        if row is not None:
            r=list(row);r[0]=p;r[2]=did;r[3]=dname;r[4]=dep;r[5]=city;r[6]=agency
            m['ko'][p]=r
            if reg is not None:m['registry'][p]=reg
    return m
def main():
    m=model();print('SYNTHETIC positions',len(m['facts']),flush=True)
    # Same runner/model, reference is the exact deployed V1.0.
    import subprocess,types
    baseline='56641abf95b04be99bb7e0e741cd7aee2fb861c6'
    def load_ref(name,path):
        mod=types.ModuleType(name);mod.__file__=str(Path(__file__).parent/path)
        exec(compile(subprocess.check_output(['git','show',baseline+':'+path],cwd=Path(__file__).parent),mod.__file__,'exec'),mod.__dict__)
        return mod
    v10e=load_ref('v10_engine','site/factu/browser_engine.py')
    v10v=load_ref('v10_views','site/factu/factu_views.py')
    v10e.detail=v10v.detail
    funcs={'cockpit':(lambda:v10e.summarize(m,{}),lambda:summarize(m,{},insights=True))}
    for v in ('pilot','diagnostic','network','history'):
        funcs[v]=(lambda v=v:v10v.detail(m,{},v),lambda v=v:detail(m,{},v))
    result={}
    for name,(a,b) in funcs.items():
        before=a();after=b();assert clean(before)==clean(after),name
        samples=[[],[]]
        for j in range(3):
            for k in ([0,1] if j%2==0 else [1,0]):
                t=time.perf_counter();out=(a,b)[k]();elapsed=time.perf_counter()-t
                assert clean(out)==clean(before),name
                samples[k].append(elapsed)
        x,y=map(statistics.median,samples)
        result[name]={'baseline_ms':round(x*1000,3),'candidate_ms':round(y*1000,3),'change_pct':round(100*(y/x-1),2),'samples_s':samples}
        print('PASS scale exact '+name,flush=True)
    print('SCALE_TIMINGS',json.dumps(result),flush=True)
    print('TOTAL_SCALE',len(result),flush=True)
if __name__=='__main__':main()
