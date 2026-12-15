"""V1.1 decision projections: independent counts, gaps, boundaries and unchanged legacy outputs."""
from test_v10_semantics import *
from browser_engine import decision_insights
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
    print('TOTAL_V11',len(checks))
if __name__=='__main__':main()
