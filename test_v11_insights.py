"""V1.1 decision projections: independent counts, gaps, boundaries and unchanged legacy outputs."""
from test_v10_semantics import *
from browser_engine import decision_insights
import random, datetime as dt
def main():
    checks=[]
    def ck(name,ok):
        assert ok,name
        print('PASS',name);checks.append(name)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'sample.xlsb';build(p);m=load_model(p)
        d=summarize(m,{},insights=True);ref=summarize(m,{})
        x=d.pop('decision')
        ck('Unchanged all existing fields',clean(d)==clean(ref))
        ck('Independent concentration',x['concentration']=={'count':2,'ko':2,'total':2})
        ck('Independent two months',x['comparison']=={'months':['2026-01','2026-02'],'eligible':[4,2],'initial_ok':[2,1],'final_ok':[3,1]})
        ck('Independent recurrence',x['persistence']['count']==1 and x['persistence']['longest']==2 and x['persistence']['leader']==['DA','Destinataire A'])
        ck('No comparison one month',summarize(m,{'month':'2026-01'},insights=True)['decision']['comparison'] is None)
        ck('No insights default', 'decision' not in ref)
        m['global']['incoherent']=1
        ck('Invalid final masked',summarize(m,{},insights=True)['decision']['comparison']['final_ok'] is None)
    a=decision_insights({'2026-01':[3,1,1],'2026-03':[5,1,1]}, {}, {('X','A'):{'2025-S52','2026-S01','2026-S03'}}, {'2025-S52','2026-S01','2026-S03'}, 0,False)
    ck('Month gap not compared',a['comparison'] is None)
    ck('Week year rollover and gap',a['persistence']['longest']==2)
    a=decision_insights({}, {}, {('X','A'):{'2026-S01','2026-S03'}}, {'2026-S01','2026-S03'},0,False)
    ck('Gap breaks consecutive weeks',a['persistence']['count']==0)
    a=decision_insights({}, {str(i):i for i in range(1,8)}, {},set(),28,False)
    ck('Top five exact',a['concentration']=={'count':5,'ko':25,'total':28})
    a=decision_insights({}, {}, {},set(),0,False)
    ck('Empty scope',a['comparison'] is None and a['persistence']['count']==0)
    # Compare optimized implementation with the exact previous V1.1 helper.
    previous=types.ModuleType('previous_v11')
    previous.__file__=str(ROOT/'site/factu/browser_engine.py')
    exec(compile(subprocess.check_output(['git','show','7bfc7f8777d92bb9261c2d63f2f1894275ab59dd:site/factu/browser_engine.py'],cwd=ROOT),previous.__file__,'exec'),previous.__dict__)
    rng=random.Random(301)
    all_weeks=[]
    for i in range(80):
        w=(dt.date(2025,9,1)+dt.timedelta(weeks=i)).isocalendar()
        all_weeks.append(f'{w.year}-S{w.week:02d}')
    for i in range(200):
        weeks=set(rng.sample(all_weeks,rng.randrange(0,45)))
        rec={(str(j),'D'+str(j)):set(rng.sample(all_weeks,rng.randrange(0,40))) for j in range(20)}
        args=({}, {},rec,weeks,0,False)
        assert decision_insights(*args)==previous.decision_insights(*args),i
    ck('Optimized consecutive calculation equals previous helper on 200 seeded scenarios',True)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'sample.xlsb';build(p);m=load_model(p)
        for fs in ({},{'client':'CA | Client A'},{'month':'2026-02'},{'week':'2026-S03'}):
            for axis,start,end in (('pickup','',''),('delivery','2026-01-01','2026-01-31'),('edi','2026-02-01','2026-02-28')):
                for search in ('','P01','absent'):
                    kw=dict(search=search,date_axis=axis,start=start,end=end,insights=True)
                    a=previous.summarize(m,fs,**kw);b=summarize(m,fs,**kw)
                    a.pop('compute_ms');b.pop('compute_ms')
                    assert a==b,(fs,axis,search)
        ck('Optimized full projection equals previous V1.1 on 36 filtered/search cases',True)
    print('TOTAL_V11',len(checks))
if __name__=='__main__':main()
