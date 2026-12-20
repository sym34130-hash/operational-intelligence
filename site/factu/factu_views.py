"""Read-only analytical projections, based on FACTU_MoteurCentral aggregation and ExtCountScope."""
from collections import Counter, defaultdict
from datetime import date,timedelta
import re,time
from factu_import import text,number,key

def norm(v):return text(v) or 'Non renseigné'
def serial(v):return (date(1899,12,30)+timedelta(days=int(v))).isoformat() if number(v) and 0<v<2958466 else ''
def zone(dep):
    if dep in ('FR2A','FR2B'):return dep
    if re.fullmatch(r'FR[0-9]{2}',dep) and 1<=int(dep[2:])<=95 and dep!='FR20':return dep
    if re.fullmatch(r'FR(?:97[1-8]|98[4-9])',dep):return 'Outre-mer'
    if re.match(r'^[A-Z]{2}',dep) and not dep.startswith('FR'):return 'International'
    return 'À vérifier'
def extras(r,d,week_label=None,as_date=serial):
    if week_label is None:
        iso=d.isocalendar()
        week_label=f'{iso.year}-S{iso.week:02d}'
    return (week_label,as_date(r.get(38)),as_date(r.get(34)),norm(r.get(24)),norm(r.get(20)),norm(r.get(21)),norm(r.get(26)),text(r.get(15)))
def rate(n,d):return 100*n/d if d else None
def rows(m):return [[k,*a] for k,a in sorted(m.items(),key=lambda x:(-x[1][0],x[0]))]
def registry(x):
    rr=iter(x.rows('__FACTU_SNAPSHOT',columns=set(range(156,168))))
    _,h=next(rr)
    if h.get(160)!='FCC-ACTIONS-MTMP-1' or h.get(166)!='FCC-RETRACE-ANALYSE-1' or not number(h.get(161)) or not 0<=h[161]<=1048575 or int(h[161])!=h[161]:raise ValueError('Registre actions non reconnu')
    count=int(h[161]);out={}
    for i,r in rr:
        if i>count+1:break
        k=key(r.get(156));a=text(r.get(157));typ=text(r.get(158));st=text(r.get(159));aid=r.get(167)
        if k in out or typ not in ('','MT','MP') or st not in ('','Oui','Non') or (not typ and st):raise ValueError('Registre actions incohérent')
        if aid in (None,''):aid=0
        elif isinstance(aid,str) and aid.isascii() and aid.isdigit():aid=int(aid)
        elif number(aid) and aid>=0 and int(aid)==aid:aid=int(aid)
        else:raise ValueError('Type action invalide')
        out[k]=(bool(a.strip() or aid),typ,st,aid)
    if len(out)!=count:raise ValueError('Registre actions incomplet')
    return out

def action_catalog(x):
    r=dict(x.rows('__FACTU_SNAPSHOT',columns={168,169,170},max_row=17))
    if r.get(1,{}).get(170)!='FCC-ACTIONS-TYPES-E1':raise ValueError('Catalogue actions non reconnu')
    return [(i,norm(r.get(i+1,{}).get(168)),text(r.get(i+1,{}).get(169))) for i in range(1,17) if text(r.get(i+1,{}).get(168))]

def in_dates(f,axis,start,end):
    if not start and not end:return True
    d={'pickup':f['date'],'delivery':f['extra'][1],'edi':f['extra'][2]}[axis]
    return bool(d and (not start or d>=start) and (not end or d<=end))

def detail(model,filters,view,mode='remaining',anomaly='',dep='',agency='',date_axis='pickup',start='',end='',all_history=False):
    t=time.perf_counter();fs={k:v for k,v in filters.items() if v};reg=model['registry'];ko=model['ko']
    if view=='history' and all_history:fs={k:v for k,v in fs.items() if k not in ('month','week','year')};start=end=''
    n=initial=neutral=inc=aq=qualified=missing=0
    pilot=Counter();ship_names=defaultdict(set);ship=defaultdict(lambda:[0,0,0]);resp=defaultdict(lambda:[0,0,0]);motifs=defaultdict(lambda:[0,0]);codes=Counter();services=Counter();mt=defaultdict(lambda:[0,0,0,0]);actions=Counter();matrix=defaultdict(Counter)
    days=defaultdict(lambda:[0,0,0,0]);periods=defaultdict(lambda:[0,0,0,0]);weeks=defaultdict(lambda:[0,0,0,0]);histmot=defaultdict(Counter);rec=defaultdict(Counter);cities=defaultdict(set)
    zones=defaultdict(lambda:[0,0,0,0]);agencies=defaultdict(lambda:[0,0,0,0]);destinations=defaultdict(lambda:[0,0,0,0]);deps=defaultdict(lambda:[0,0,0,0]);net_i=net_r=focus_n=focus_ko=detail_n=detail_ko=0
    for k,f in model['facts'].items():
        if (fs and any(f[d]!=v for d,v in fs.items())) or f['state']=='PENDING':continue
        week,delivery,edi,department,did,dname,city,sid=f['extra']
        if start or end:
            ds={'pickup':f['date'],'delivery':delivery,'edi':edi}[date_axis]
            if not ds:missing+=1;continue
            if start and ds<start or end and ds>end:continue
        n+=1;ki=int(f['state']==0);neu=f['neutral'];rem=ki-neu;initial+=ki;neutral+=neu;bad=int(f['control']=='INCOHÉRENT');inc+=bad;aq+=int(f['control']=='À qualifier');qualified+=int(f['control']=='OK')
        has,typ,st,aid=reg.get(k,(False,'','',0)) if ki else (False,'','',0)
        if view=='pilot':
            pilot['day']+=f['day'];pilot['hour']+=f['hour'];pilot['code_ok']+=int(f['code']=='OK');pilot['missing_code']+=int(f['code']=='Non renseigné');pilot['rc']+=int(f['code']=='RC');pilot['untyped']+=int(ki and f['motif']=='Non typée')
            ship_names[sid].add(f['sender']);a=ship[sid];a[0]+=1;a[1]+=ki;a[2]+=rem
        elif view=='diagnostic' and ki:
            q=ko[k];label=text(q[9]) if f['control']=='OK' else f['control'];a=resp[label];a[0]+=1;a[1]+=rem;a[2]+=has
            if label=='STEF Agen':services[text(q[10])]+=1
            a=motifs[f['motif']];a[0]+=1;a[1]+=rem;codes['OK (KO OTIF)' if f['code']=='OK' else f['code']]+=1
            if typ in ('MT','MP'):
                a=mt[typ];a[0]+=1;a[1]+=st=='Oui';a[2]+=st=='Non';a[3]+=not st
            if has:actions[text(q[15]) or 'Sans type renseigné']+=1;matrix[aid][label]+=1
        elif view=='network':
            match=ki and (not anomaly or anomaly=='Motif : '+f['motif'] or anomaly=='Code : '+('OK (KO OTIF)' if f['code']=='OK' else f['code']))
            ni=int(bool(match));nr=ni*(1-neu);selected=ni if mode=='initial' else nr;net_i+=ni;net_r+=nr
            for a in (zones[zone(department)],deps[department]):a[0]+=1;a[1]+=selected;a[2]+=ni;a[3]+=ni*has
            if not dep or department==dep:
                focus_n+=1;focus_ko+=selected;a=agencies[f['agency']];a[0]+=1;a[1]+=selected;a[2]+=ni;a[3]+=ni*has
                if not agency or f['agency']==agency:
                    detail_n+=1;detail_ko+=selected;a=destinations[(did,dname,department,city,f['agency'])];a[0]+=1;a[1]+=selected;a[2]+=ni;a[3]+=ni*has
        elif view=='history':
            for a in (days[f['date']],periods[f['month']],weeks[week]):a[0]+=1;a[1]+=ki;a[2]+=neu;a[3]+=bad
            if ki:histmot[f['motif']][week]+=1;rec[(did,dname)][week]+=1;cities[(did,dname)].add(city)
    out={'eligible':n,'initial_ko':initial,'neutral':neutral,'remaining':initial-neutral,'initial_pct':rate(n-initial,n),'final_pct':None if inc or model.get('global',{}).get('incoherent',0) else rate(n-initial+neutral,n),'incoherent':inc,'global_incoherent':model.get('global',{}).get('incoherent',inc),'to_qualify':aq,'qualified':qualified,'missing_dates':missing}
    if view=='pilot':
        ranking=sorted(([next(iter(ship_names[k])) if len(ship_names[k])==1 else k+' · Plusieurs libellés',*a,rate(a[2],a[0])] for k,a in ship.items() if a[2]),key=lambda a:(-a[3],a[0]))
        out.update(pilot=dict(pilot),sender_rank=ranking,sender_count=len(ranking),top6_pct=rate(sum(a[3] for a in ranking[:6]),initial-neutral))
        # All eligible senders, including those with no remaining KO; legacy ranking unchanged.
        out['sender_matrix']=sorted(([next(iter(ship_names[k])) if len(ship_names[k])==1 else k+' · Plusieurs libellés',*a,rate(a[2],a[0]),k] for k,a in ship.items()),key=lambda r:(-r[3],r[0],r[5]))
    elif view=='diagnostic':
        catalog=model.get('action_catalog',[]);known={i for i,_,_ in catalog};cats=[(i,label,active) for i,label,active in catalog]+[(0,'Non catégorisé','')]+[(i,'ID '+str(i)+' non reconnu','') for i in sorted(set(matrix)-known-{0})]
        labels=('Client','STEF Agen','Réseau','À qualifier','INCOHÉRENT')
        out['action_matrix']=[[label,active,*[matrix[i][k] for k in labels],sum(matrix[i].values())] for i,label,active in cats]
        out['action_matrix_totals']=[sum(v[k] for v in matrix.values()) for k in labels]+[sum(sum(v.values()) for v in matrix.values())]
        out.update(responsibilities=rows(resp),motifs=rows(motifs),codes=codes.most_common(),services=services.most_common(),mtmp=[[k,*mt[k]] for k in ('MT','MP')],actions=actions.most_common(),action_count=sum(actions.values()))
    elif view=='network':
        def netrows(m,limit=None):
            a=sorted(([*((k,) if isinstance(k,str) else k),*v,rate(v[1],v[0]),rate(v[3],v[2])] for k,v in m.items()),key=lambda r:(-r[-5],str(r[0])))
            return a if limit is None else a[:limit]
        destpos={k:v for k,v in destinations.items() if v[1]}
        out.update(network_initial=net_i,network_remaining=net_r,selected=net_i if mode=='initial' else net_r,focus_n=focus_n,focus_ko=focus_ko,detail_n=detail_n,detail_ko=detail_ko,zones=netrows(zones),departments=netrows(deps),agencies=netrows(agencies),destinations=netrows(destpos),destination_count=len(destpos))
    elif view=='history':
        out.update(days=sorted(days.items()),months=sorted(periods.items()),weeks=sorted(weeks.items()),motifs=sorted([[k,sum(v.values()),len(v)] for k,v in histmot.items()],key=lambda r:(-r[1],r[0])),recurrence=sorted([[k[0],k[1],next(iter(cities[k])) if len(cities[k])==1 else 'Plusieurs localités',len(v),sum(v.values())] for k,v in rec.items() if len(v)>=2],key=lambda r:(-r[3],-r[4],r[0],r[1])),recurrence_count=sum(len(v)>=2 for v in rec.values()))
        # Additive projection only: reuse the existing KO initial recurrence counts.
        calendar_weeks=sorted(weeks)[-12:]
        # Search/ranking operates over the displayed window, not the historical top 12.
        calendar_rows=[]
        for (did,dname),counts in rec.items():
            values=[counts.get(w,0) for w in calendar_weeks]
            if any(values):calendar_rows.append([did,dname,values])
        calendar_rows.sort(key=lambda r:(-sum(v>0 for v in r[2]),-sum(r[2]),r[0],r[1]))
        out['recurrence_calendar']={'weeks':calendar_weeks,'rows':calendar_rows}
    out['compute_ms']=round((time.perf_counter()-t)*1000,2);return out

def structural_profiles(model,filters,date_axis='pickup',start='',end='',all_history=False):
    """Optional read-only projection; use the existing history scope and ISO pickup weeks."""
    fs={k:v for k,v in filters.items() if v}
    if all_history:
        fs={k:v for k,v in fs.items() if k not in ('month','week','year')};start=end=''
    def selected():
        for f in model['facts'].values():
            if f['state']=='PENDING' or (fs and any(f[d]!=v for d,v in fs.items())) or not in_dates(f,date_axis,start,end):continue
            yield f
    observed={f['extra'][0] for f in selected()}
    window=[]
    if len(observed)>=2:
        lo,hi=min(observed),max(observed)
        first=date.fromisocalendar(int(lo[:4]),int(lo[-2:]),1);last=date.fromisocalendar(int(hi[:4]),int(hi[-2:]),1)
        cur=max(first+timedelta(weeks=1),last-timedelta(weeks=8))
        while cur<last:
            iso=cur.isocalendar();window.append(f'{iso.year}-S{iso.week:02d}');cur+=timedelta(weeks=1)
    indices={w:i for i,w in enumerate(window)};groups={}
    if len(window)>=4:
        for f in selected():
            week,_,_,_,did,dname,*_=f['extra'];i=indices.get(week)
            if i is None:continue
            key=(did,dname)
            if key not in groups:groups[key]=[[0,0] for _ in window]
            cell=groups[key][i];cell[0]+=1;cell[1]+=int(f['state']==0)
    return {'weeks':window,'rows':[[*k,cells] for k,cells in groups.items() if any(c[1] for c in cells)]}
