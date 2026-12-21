import argparse, collections, datetime as dt, hashlib, json, math, os, threading, time, urllib.parse, sys, traceback, uuid

from pathlib import Path
from functools import lru_cache

from factu_import import XLSB,key,text,number,cached_status,expected_aw,qualification

from factu_views import extras,registry,detail,in_dates,action_catalog,structural_profiles

ROOT=Path(__file__).resolve().parent

DIMENSIONS=('group','client','sender','month','week','year')

KO_FIELDS=(9,10,11,15,16,17,18,19)

LITE_MARKER = "FCC-FACTU-LITE-NEUF-1"

def same_source_value(a,b):
    if a in (None, "") and b in (None, ""):
        return True
    if number(a) and number(b):
        return abs(a-b) <= 1e-9
    return type(a) is type(b) and a == b

def lite_metadata(x):
    rows=dict(x.rows('Traitement KO',columns={21,23,25,26,27},max_row=17))
    if rows.get(1,{}).get(21)!=LITE_MARKER:
        raise ValueError('Format Excel Lite non reconnu')
    if rows.get(2,{}).get(21)!='PRET':
        raise ValueError('Excel Lite non actualisé ; lancer Actualiser KO et enregistrer')
    services=[text(rows.get(i,{}).get(23)) for i in range(2,11)]
    if len(set(s.casefold() for s in services))!=9 or not all(s and s==s.strip() for s in services):
        raise ValueError('Référentiel services Excel Lite invalide')
    catalog=[]
    for i in range(1,17):
        r=rows.get(i+1,{})
        if r.get(25)!=i:
            raise ValueError('Catalogue actions Excel Lite invalide')
        label=text(r.get(26)); active=text(r.get(27))
        if label:
            catalog.append((i,label,active))
    if len({v[1] for v in catalog})!=len(catalog):
        raise ValueError('Libellés du catalogue ambigus')
    counts=[rows.get(i,{}).get(21) for i in (4,5)]
    if any(not number(n) or n<0 or int(n)!=n for n in counts):
        raise ValueError('Volumes de synchronisation Excel Lite invalides')
    return services,catalog,tuple(map(int,counts))

def lite_actions(ko,catalog):
    ids={label:i for i,label,_ in catalog}; out={}
    for k,row in ko.items():
        label,action,typ,retrace=map(text,(row[15],row[16],row[17],row[18]))
        if typ not in ('','MT','MP') or retrace not in ('','Oui','Non') or (not typ and retrace):
            raise ValueError('Registre actions Excel Lite incohérent (MT/MP ou Retrace)')
        aid=ids.get(label,0)
        if action.strip() or aid or typ or retrace or text(row[19]):
            out[k]=(bool(action.strip() or aid),typ,retrace,aid)
    return out

def lite_expected_fields(raw):
    a=[raw[i] for i in (29,16,20,21,24,26,9,42,43)]
    a[7]=text(a[7]) or 'Non renseigné'
    motif=text(a[8]);a[8]='Non typée' if not motif or motif.casefold()=='aucun' else motif
    return a

def _calendar_fields(day):
    d=dt.date(1899,12,30)+dt.timedelta(days=day)
    jan=dt.date(d.year,1,1)
    iso=d.isocalendar()
    week=1+((d-jan).days+(jan.weekday()+1)%7)//7
    return d,d.isoformat(),str(d.year),f'{d.year:04d}-{d.month:02d}',f'{iso.year}-S{iso.week:02d}',(iso.week,week)

def load_model(path, progress=None):
    # Scoped to this load. Validate Excel inputs before caching calendar fields.
    calendar_fields=lru_cache(maxsize=4096)(_calendar_fields)
    def serial(v):
        return calendar_fields(int(v))[1] if number(v) and 0<v<2958466 else ''
    progress = progress or (lambda stage: None)
    progress("Vérification du fichier enregistré")
    start=time.perf_counter(); path=Path(path); before=hashlib.file_digest(path.open('rb'),'sha256').hexdigest(); facts={}; ko={}; raw=0; duplicates=0; max_date=None
    with XLSB(path) as x:
        lite=set(x.sheets)=={'BDDfactu','Traitement KO'}
        expected_ko={}; snapshots={}
        if lite:
            services,catalog,sync_counts=lite_metadata(x)
        else:
            menu=dict(x.rows('Menu',max_row=27)); services=[text(menu.get(i,{}).get(10)) for i in range(19,28)]
            if len(set(services))!=9 or not all(services):raise ValueError('Référentiel services illisible')
        selected={1,2,5,9,10,11,12,13,15,16,24,26,29,33,42,43,44,45,46,47,48}
        # Read all A:AX values to detect nonempty rows without an ID, and all required source validations.
        progress('Lecture et contrôle de BDDfactu')
        for row,r in x.rows('BDDfactu'):
            if row==1:
                headers=[r.get(c) for c in range(56)]
                if headers[29]!='N° Position' or headers[48]!='Nb Pos. OTIF' or any(not isinstance(h,str) or not h for h in headers) or len(set(headers))!=56:raise ValueError('Schéma BDD non reconnu')
                continue
            if r.get(29) in (None,'') and not any(v not in (None,'') for c,v in r.items() if c<50):continue
            raw+=1; k=key(r.get(29));duplicates+=int(k in facts)
            # XLSB.cell represents an Excel error by a plain dict. Only its
            # presence requires the column-specific error scan.
            if dict in map(type,r.values()) and any(isinstance(v,dict) for c,v in r.items() if c<50):raise ValueError('Erreur Excel source')
            status=cached_status(r); calc=expected_aw(r)
            if status=='INVALID' or status!=calc:raise ValueError('Statut AW divergent ou non valide ; actualiser Excel')
            if not number(r.get(33)) or not 0<r[33]<2958466:raise ValueError('Date enlèvement non valide')
            d,date_label,year,month,week_label,weeks=calendar_fields(int(r[33]))
            if status in (0,1):
                if r.get(5)!='0058' or not number(r.get(44)) or r[44]!=1 or any(not number(r.get(c)) or r[c] not in (0,1) for c in (45,46,47)) or any(not isinstance(r.get(c),str) or not r[c] for c in (11,13,15)) or any(r.get(c) is not None and not isinstance(r.get(c),str) for c in (9,20)) or r.get(2)!=d.year*100+d.month:raise ValueError('Source éligible hors contrôles métier observés')
                if r.get(1) not in weeks:raise ValueError('Semaine source non valide')
                if status==1 and text(r.get(42))!='OK':raise ValueError('Émargement source non conforme')
            if lite:
                if status==0:
                    expected_ko[k]=tuple(r.get(c) for c in range(50))
                else:
                    expected_ko.pop(k,None)
            max_date=max(d,max_date) if max_date else d
            motif=text(r.get(43));motif='Non typée' if not motif or motif.casefold()=='aucun' else motif
            facts[k]={'id':r[29],'state':status,'group':text(r.get(13)),'client':f'{text(r.get(12))} | {text(r.get(11))}','sender':f'{text(r.get(16))} | {text(r.get(15))}','month':month,'agency':text(r.get(9)) or 'Non renseigné','motif':motif,'code':text(r.get(42)) or 'Non renseigné','date':date_label,'neutral':0,'control':'','day':r.get(45),'hour':r.get(46),'week':week_label,'year':year,'extra':extras(r,d,week_label,serial)}
        if not facts:raise ValueError('BDD vide')
        if not lite:
            marker=dict(x.rows('Traitement KO',columns={23},max_row=3))
            if marker.get(1,{}).get(23)!='FCC-KO-K1-1' or marker.get(2,{}).get(23)!='PRET':raise ValueError('Traitement KO non prêt ; ouvrir, appliquer et enregistrer dans Excel')
        progress("Lecture et rapprochement du Traitement KO")
        kh=None
        for row,r in x.rows('Traitement KO',columns=(set(range(20))|set(range(52,102))) if lite else None):
            if lite and row>=7 and r.get(81) not in (None,''):
                sk=key(r[81]);
                if sk in snapshots:raise ValueError('Instantané KO Excel Lite dupliqué')
                snapshots[sk]=tuple(r.get(c) for c in range(52,102))
            if row==6:
                kh=[r.get(c) for c in range(20)]
                if not all(isinstance(h,str) and h for h in kh) or len(set(kh))!=20 or kh[0]!='N° Position':raise ValueError('Schéma Traitement KO non reconnu')
                continue
            if row<7 or not any(v not in (None,'') for c,v in r.items() if c<20):continue
            k=key(r.get(0))
            if k in ko or k not in facts or facts[k]['state']!=0 or facts[k]['id']!=r.get(0):raise ValueError('Clé KO absente, orpheline ou dupliquée')
            if any(isinstance(v,dict) for c,v in r.items() if c<20):raise ValueError('Erreur Excel dans Traitement KO')
            if lite:
                raw_ko=expected_ko[k]
                if any(not same_source_value(r.get(i),v) for i,v in enumerate(lite_expected_fields(raw_ko))):
                    raise ValueError('Détail KO Excel Lite obsolète ; actualiser les KO')
            control,neutral=qualification(r,services)
            if text(r.get(12))!=control or r.get(13)!=neutral:raise ValueError('Contrôle ou neutralisation non publié dans Excel')
            facts[k]['neutral']=neutral;facts[k]['control']=control
            ko[k]=[r.get(c) for c in range(20)]
        if kh is None or sum(f['state']==0 for f in facts.values())!=len(ko):raise ValueError('KO manquants ; actualiser Excel')
        progress("Vérification de la synchronisation et des qualifications")
        freshness={}
        if lite:
            if (raw,len(ko))!=sync_counts:
                raise ValueError('Volumes Excel Lite modifiés depuis la dernière synchronisation')
            if set(snapshots)!=set(expected_ko):
                raise ValueError('Instantané de synchronisation Excel Lite incomplet')
            for k,raw_ko in expected_ko.items():
                if any(not same_source_value(a,b) for a,b in zip(raw_ko,snapshots[k])):
                    raise ValueError('Source KO modifiée depuis la synchronisation Excel Lite ; Actualiser KO')
            action_registry=lite_actions(ko,catalog)
        else:
            action_registry=registry(x);catalog=action_catalog(x)
            for name in ('Diagnostic','Pilote','Impact réseau','Historique','__FACTU_MOTEUR'):
                rr=dict(x.rows(name,max_row=15));freshness[name]=any(isinstance(v,str) and any(t in v.upper() for t in ('OBSOLET','NON VALIDE','INDISPONIBLE','A ACTUALISER')) for r in rr.values() for v in r.values())
    after=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
    if before!=after:raise ValueError('Classeur modifié pendant la lecture. Enregistrer et relancer.')
    progress("Préparation des indicateurs et filtres")
    opts={d:sorted({f[d] for f in facts.values()}) for d in DIMENSIONS}
    result={'facts':facts,'ko':ko,'registry':action_registry,'action_catalog':catalog,'headers':kh,'options':opts,'source':path.name,'source_sha256':before,'raw':raw,'duplicates':duplicates,'last_pickup':max_date.isoformat(),'stale_views':freshness,'import_seconds':round(time.perf_counter()-start,3),'loaded_at':dt.datetime.now().astimezone().isoformat(timespec='seconds')}
    result['global']=summarize(result,{},'client',1,'','all',False)
    result['network_options']={'anomaly':sorted({'Motif : '+f['motif'] for f in facts.values() if f['state']==0}|{'Code : '+('OK (KO OTIF)' if f['code']=='OK' else f['code']) for f in facts.values() if f['state']==0}),'dep':sorted({f['extra'][3] for f in facts.values() if f['state'] in (0,1)}),'agency':sorted({f['agency'] for f in facts.values() if f['state'] in (0,1)})}
    return result

def ko_context_match(f,context):
    if not context:return True
    mode,anomaly,dep,agency,destination=context
    if mode=='remaining' and f['neutral']:return False
    code='OK (KO OTIF)' if f['code']=='OK' else f['code']
    if anomaly and anomaly not in ('Motif : '+f['motif'],'Code : '+code):return False
    if agency and f['agency']!=agency:return False
    _,_,_,department,did,dname,city,_=f['extra']
    if dep and department!=dep:return False
    return not destination or destination==(did,dname,department,city,f['agency'])

def parse_ko_context(raw,model):
    if not raw:return None
    d=json.loads(raw)
    if not isinstance(d,dict) or set(d)!=set(('mode','anomaly','dep','agency','destination')):raise ValueError('Focus invalide')
    if d['mode'] not in ('initial','remaining'):raise ValueError('Mode invalide')
    for k in ('anomaly','dep','agency'):
        if not isinstance(d[k],str) or (d[k] and d[k] not in model['network_options'][k]):raise ValueError('Focus invalide')
    dest=d['destination']
    if dest is not None and (not isinstance(dest,list) or len(dest)!=5 or any(not isinstance(v,str) for v in dest)):raise ValueError('Destinataire invalide')
    return (d['mode'],d['anomaly'],d['dep'],d['agency'],tuple(dest) if dest else ())

def decision_insights(monthly,senders,recipients,active_weeks,remaining,invalid):
    """Descriptive projections, not alerts or business rules."""
    months=sorted((m,a) for m,a in monthly.items() if m and a[0]>0)
    comparison=None
    if len(months)>=2:
        (m1,a),(m2,b)=months[-2:]
        try:
            d1=dt.date.fromisoformat(m1+'-01');d2=dt.date.fromisoformat(m2+'-01')
            adjacent=(d2.year*12+d2.month)-(d1.year*12+d1.month)==1
        except ValueError:adjacent=False
        if adjacent:
            comparison={'months':[m1,m2],'eligible':[a[0],b[0]],'initial_ok':[a[0]-a[1],b[0]-b[1]],'final_ok':None if invalid else [a[0]-a[2],b[0]-b[2]]}
    top=sorted(senders.items(),key=lambda r:(-r[1],r[0]))[:5]
    weeks=sorted(active_weeks)[-12:]
    def monday(w):
        try:return dt.date.fromisocalendar(int(w[:4]),int(w[6:]),1)
        except (ValueError,TypeError):return None
    # Compact bit positions preserve true calendar gaps (at least one zero bit).
    bits={};previous=None;position=-1
    for w in weeks:
        day=monday(w)
        if day is None:
            previous=None;continue
        position+=1 if previous is not None and (day-previous).days==7 else 2
        bits[w]=1<<position;previous=day
    window=set(bits);count=longest=0;leader=None
    for ident,observed in recipients.items():
        if len(observed)<2:continue
        mask=sum(bits[w] for w in observed & window)
        best=0
        while mask:
            best+=1;mask&=mask<<1
        if best<2:continue
        count+=1
        if best>longest or (best==longest and (leader is None or ident<leader)):
            longest=best;leader=ident
    return {'comparison':comparison,'concentration':{'count':len(top),'ko':sum(r[1] for r in top),'total':remaining},'persistence':{'weeks':weeks,'count':count,'longest':longest,'leader':list(leader) if leader else None}}

def month_comparison(facts,filters,date_axis,start,end,current):
    """Compare the active pickup month in isolation. Never widen the dashboard scope."""
    from calendar import monthrange
    month=filters.get('month')
    if not month:
        # A custom interval is comparable only if it denotes a complete pickup month.
        if date_axis!='pickup' or not start or not end or start[:7]!=end[:7]:return None
        first=dt.date.fromisoformat(start)
        if first.day!=1 or int(end[-2:])!=monthrange(first.year,first.month)[1]:return None
        month=start[:7]
    first=dt.date.fromisoformat(month+'-01')
    last=first.replace(day=monthrange(first.year,first.month)[1])
    previous=first-dt.timedelta(days=1)
    prior=previous.isoformat()[:7]
    answer={'month':month,'eligible':[0,current['eligible']],'finalOK':[0,current['eligible']-current['remaining']],'warning':''}
    if filters.get('week') or ((start or end) and (date_axis!='pickup' or start>first.isoformat() or (end and end<last.isoformat()))):
        answer['blocked']='Retirez la semaine ou les dates spécifiques pour comparer deux mois entiers.'
        return answer
    # Match the same business dimensions, including when January follows December.
    # Calendar bounds describe the actual records, not an assertion of completeness.
    scopes=tuple((d,v) for d,v in filters.items() if v and d not in ('month','year','week'))
    dates={prior:set(),month:set()}
    for f in facts.values():
        key=f['month']
        if key not in dates or f['state']=='PENDING' or (scopes and any(f[d]!=v for d,v in scopes)):continue
        dates[key].add(f['date'])
        if key==prior:
            answer['eligible'][0]+=1
            answer['finalOK'][0]+=int(f['state']==1)+f['neutral']
    if answer['eligible'][0] and answer['eligible'][1]:
        observed=[(min(v),max(v)) for v in dates.values()]
        bounds=[(previous.replace(day=1).isoformat(),previous.isoformat()),(first.isoformat(),last.isoformat())]
        if observed!=bounds:
            def short(d):return d[8:10]+'/'+d[5:7]
            answer['warning']='Dates observées du '+short(observed[0][0])+' au '+short(observed[0][1])+' et du '+short(observed[1][0])+' au '+short(observed[1][1])+'. Mois potentiellement incomplets.'
    return answer

def summarize(model,filters,axis='client',page=1,search='',qfilter='all',include_ko=True,date_axis='pickup',start='',end='',ko_context=None,insights=False):
    t=time.perf_counter(); facts=model['facts'];g=collections.defaultdict(lambda:[0,0,0]);monthly=collections.defaultdict(lambda:[0,0,0]); reasons=collections.defaultdict(lambda:[0,0]); controls=collections.Counter(); resp=collections.Counter();actions=collections.Counter(); pending=eligible=ok=neutral=matched=0; selected=[]; total=0
    senders=collections.Counter();recipients=collections.defaultdict(set);active_weeks=set()
    # On the cockpit only, tally the same eligible positions and remaining KO
    # as the agency ranking, independently of the selected chart axis.
    agencies=collections.defaultdict(lambda:[0,0]) if insights else None
    fs=tuple((d,v) for d,v in filters.items() if v);date_filter=bool(start or end);needle=search.casefold()
    for k,f in facts.items():
        if (fs and any(f[d]!=v for d,v in fs)) or (date_filter and not in_dates(f,date_axis,start,end)):continue
        total+=1
        if f['state']=='PENDING':pending+=1;continue
        eligible+=1; ok+=int(f['state']==1);neutral+=f['neutral'];ko_flag=int(f['state']==0); rem=ko_flag-f['neutral']
        for arr in (g[f[axis]],monthly[f['month']]):arr[0]+=1;arr[1]+=ko_flag;arr[2]+=rem
        if insights:
            active_weeks.add(f['extra'][0])
            agency=agencies[f['agency']]
            agency[0]+=1
            agency[1]+=rem
        if not ko_flag:continue
        if insights:
            week,_,_,_,did,dname,_,sid=f['extra']
            if rem:senders[sid]+=rem
            recipients[(did,dname)].add(week)
        controls[f['control']]+=1; reasons[f['motif']][0]+=1; reasons[f['motif']][1]+=rem
        row=model['ko'][k];resp[text(row[9]) if f['control']=='OK' else f['control']]+=1
        if text(row[15]) or text(row[16]):actions['Avec action']+=1
        if text(row[17]):actions[text(row[17])]+=1
        if text(row[18]):actions['Retrace '+text(row[18])]+=1
        if include_ko and (not ko_context or ko_context_match(f,ko_context)) and (qfilter=='all' or f['control']==qfilter) and (not needle or any(needle in text(v).casefold() for v in row)):
            if (page-1)*50<=matched<page*50:selected.append(row)
            matched+=1
    initial_ko=eligible-ok; ranked=sorted(g.items(),key=lambda x:(-x[1][2],x[0]))[:12]
    result={'positions':total,'eligible':eligible,'pending':pending,'initial_ok':ok,'initial_ko':initial_ko,'neutral':neutral,'remaining':initial_ko-neutral,'initial_pct':100*ok/eligible if eligible else None,'final_pct':100*(ok+neutral)/eligible if eligible and not controls['INCOHÉRENT'] and not model.get('global',{}).get('incoherent',0) else None,'incoherent':controls['INCOHÉRENT'],'global_incoherent':model.get('global',{}).get('incoherent',controls['INCOHÉRENT']),'to_qualify':controls['À qualifier'],'qualified':controls['OK'],'ranked':ranked,'monthly':sorted(monthly.items()),'motifs':sorted(reasons.items(),key=lambda x:(-x[1][1],x[0])),'responsibilities':resp,'actions':actions,'ko_total':matched,'ko_rows':selected,'ko_page':page,'compute_ms':round(1000*(time.perf_counter()-t),2)}
    if insights:result['decision']=decision_insights(monthly,senders,recipients,active_weeks,result['remaining'],result['global_incoherent'] or result['incoherent'])
    if insights and eligible and not (result['global_incoherent'] or result['incoherent']):
        if result['remaining']>0:
            most=max(row[1] for row in agencies.values())
            result['decision']['top_agencies']=[{'code':code,'n':n,'ko':ko} for code,(n,ko) in agencies.items() if ko==most]
        comparison=month_comparison(facts,filters,date_axis,start,end,result)
        if comparison:result['decision']['month_context']=comparison
    result['compute_ms']=round(1000*(time.perf_counter()-t),2)
    return result

def cached(m,cache_key,compute):
    with lock:
        cache=m.setdefault('_responses',collections.OrderedDict())
        if cache_key in cache:
            value,size=cache.pop(cache_key);cache[cache_key]=(value,size)
            return {**value,'cache_hit':True}
    value=compute();size=len(json.dumps(value,ensure_ascii=False).encode())
    if size<=4_000_000:
        with lock:
            cache=m.setdefault('_responses',collections.OrderedDict());cache[cache_key]=(value,size)
            while len(cache)>12 or sum(x[1] for x in cache.values())>8_000_000:cache.popitem(last=False)
    return {**value,'cache_hit':False}

def date_filters(q):
    ax=q.get('date_axis',['pickup'])[0];start=q.get('start',[''])[0];end=q.get('end',[''])[0]
    if ax not in ('pickup','delivery','edi'):raise ValueError()
    for d in (start,end):
        if d and dt.date.fromisoformat(d).isoformat()!=d:raise ValueError()
    if start and end and start>end:raise ValueError()
    return ax,start,end

from contextlib import nullcontext
lock=nullcontext()
class BrowserAPI:
    def __init__(self):self.model=None
    def send(self,status,data):return status,data
    def send_analysis(self,m,value):return self.send(200,{**value,"generation":m["generation"]})
    def analysis_route(self,u,q,m):
        if u.path=='/api/detail':
            try:
                fs={d:q.get(d,[''])[0] for d in DIMENSIONS}; v=q.get('view',['pilot'])[0]; mode=q.get('mode',['remaining'])[0]; an=q.get('anomaly',[''])[0]; dep=q.get('dep',[''])[0]; ag=q.get('agency',[''])[0]; ax=q.get('date_axis',['pickup'])[0]; start=q.get('start',[''])[0]; end=q.get('end',[''])[0]
                if v not in ('pilot','diagnostic','network','history') or mode not in ('initial','remaining') or ax not in ('pickup','delivery','edi') or any(val and val not in m['options'][d] for d,val in fs.items()) or any(val and val not in m['network_options'][k] for k,val in (('anomaly',an),('dep',dep),('agency',ag))):raise ValueError()
                for d in (start,end):
                    if d and dt.date.fromisoformat(d).isoformat()!=d:raise ValueError()
                if start and end and start>end:raise ValueError()
                if v=='history' and q.get('structural',['0'])[0]=='1':
                    full=q.get('all_history',['0'])[0]=='1';return self.send_analysis(m,cached(m,('structural',tuple(fs.items()),ax,start,end,full),lambda:structural_profiles(m,fs,ax,start,end,full)))
                args=(v,mode,an,dep,ag,ax,start,end,q.get('all_history',['0'])[0]=='1');return self.send_analysis(m,cached(m,('detail',tuple(fs.items()),args),lambda:detail(m,fs,*args)))
            except ValueError:return self.send(400,{'error':'Filtre non reconnu'})
        if u.path=='/api/scope':
            try:
                fs={d:q.get(d,[''])[0] for d in DIMENSIONS};axis=q.get('axis',['client'])[0];page=int(q.get('page',['1'])[0]);search=q.get('search',[''])[0];qf=q.get('qfilter',['all'])[0]
                if axis not in ('client','sender','agency','group') or not 1<=page<=100000 or len(search)>200 or qf not in ('all','OK','INCOHÉRENT','À qualifier') or any(v and v not in m['options'][d] for d,v in fs.items()):raise ValueError()
                ax,start,end=date_filters(q);focus=parse_ko_context(q.get('ko_context',[''])[0],m);args=(axis,page,search,qf,True,ax,start,end,focus,q.get('insights',['0'])[0]=='1');return self.send_analysis(m,cached(m,('scope',tuple(fs.items()),args),lambda:summarize(m,fs,*args)))
            except ValueError:return self.send(400,{'error':'Filtre non reconnu'})
        return self.send(404,{'error':'Introuvable'})

    def load(self,path,progress=None,loaded_at=None):
        new=load_model(path,progress)
        new['generation']=uuid.uuid4().hex
        if loaded_at:new['loaded_at']=loaded_at
        self.model=new
        return self.meta()
    def meta(self):
        m=self.model
        return {k:m[k] for k in ('headers','options','source','raw','duplicates','last_pickup','stale_views','import_seconds','loaded_at','network_options','generation')}
    def request(self,path):
        m=self.model;u=urllib.parse.urlparse(path);q=urllib.parse.parse_qs(u.query)
        if m is None:return self.send(503,{'error':'Importer une BDD Factu'})
        if u.path=='/api/meta':return self.send(200,self.meta())
        if u.path not in ('/api/detail','/api/scope'):return self.send(404,{'error':'Introuvable'})
        expected=q.get('generation',[None])[0]
        if expected is not None and expected!=m['generation']:return self.send(409,{'error':'Version des données modifiée','code':'GENERATION_CHANGED'})
        return self.analysis_route(u,q,m)
api=BrowserAPI()
def import_local(path,loaded_at=None,progress=None):
    return json.dumps(api.load(path,progress,loaded_at),ensure_ascii=False,allow_nan=False)
def query_local(path):
    return json.dumps(api.request(path),ensure_ascii=False,allow_nan=False)

