"""Independent LIV core rule calculation from source flags saved by Excel."""
from datetime import datetime,timedelta
from collections import Counter
import pyxlsb

def need(ok,msg):
 if not ok: raise ValueError(msg)
def txt(v):return '' if v is None else str(int(v)) if isinstance(v,float) and v.is_integer() else str(v)
def dim(v):
 s=txt(v).strip(' ').upper();need(s not in ('TOUS','(VIDE)'),'Dimension réservée');return s or '(VIDE)'
def flag(v):
 need(not isinstance(v,bool) and v in (0,1,'0','1'),'Indicateur invalide');return int(v)
def decode(v):
 for a,b in [('%0A','\n'),('%0D','\r'),('%7C','|'),('%25','%')]:v=v.replace(a,b)
 return v
_ACCENTS=str.maketrans('éèêàÉ','eeeaE')
def calc(v,calendar=None):
 need(isinstance(v[29],str) and v[29].strip(' '),'Position non texte ou vide');k=v[29].strip(' ').upper();need(flag(v[44])==1,'AS différent de 1')
 d,h,b=map(flag,v[45:48]);need(b==d*h,'AV incohérent');aq=txt(v[42]).strip(' ').upper();cause=txt(v[43]).strip(' ').translate(_ACCENTS).upper() if aq!='OK' or not b else ''
 waiting=not aq and cause in ('','AUCUN');ok=int(b==1 and aq=='OK');need(txt(v[48])=='' if waiting else flag(v[48])==ok,'AW diverge du recalcul');need(all(isinstance(v[i],str) and v[i].strip(' ') for i in [5,9]),'Agence non texte')
 zone=dim(v[27]);excluded=' '.join(zone.replace('\xa0',' ').strip(' ').split()) in ('HORS ZONE','HORS ZONES')
 if excluded:return k,'hors_zone',None
 if waiting:return k,'attente',None
 period=['SANS DATE']*3
 if txt(v[37]).strip(' '):
  serial=float(v[37]);need(61<=serial<2958465,'Date hors plage');day_id=int(serial)
  if calendar is not None and day_id in calendar:period=calendar[day_id]
  else:
   day=datetime(1899,12,30)+timedelta(days=day_id);y,w,_=day.isocalendar();period=[f'{day.year:04}',f'{day.year:04}-{day.month:02}',f'{y:04}-S{w:02}']
   if calendar is not None and len(calendar)<4096:calendar[day_id]=period
 return k,'eligible',period+[dim(v[i]) for i in [5,28,31,32,27]]+[aq,cause,f'{d}{h}{b}{ok}']
def audit(w,rows):
 ref={r[0]:r for r in rows};counts=Counter();seen=set();diff=Counter();last=0
 with w.get_sheet('BDDliv') as s:
  for rr in s.rows(sparse=True):
   rn=rr[0].r+1
   if rn==1:need(rr[29].v=='N° Position' and rr[48].v=='Nb Pos. OTIF','En-têtes source');continue
   v=[c.v for c in rr[:50]]
   if not any(x is not None and x!='' for x in v):continue
   v += [None]*(50-len(v));last=rn
   try:k,status,data=calc(v)
   except (ValueError,TypeError) as e:raise ValueError(f'BDDliv ligne {rn}: {e}') from e
   need(k not in seen,'Doublon source : arbitrage nécessaire');seen.add(k);counts[status]+=1
   if status=='eligible':
    r=ref.get(k)
    if r is None:diff['missing']+=1;continue
    for name,a,b in zip(['year','month','week','agency','trip','temp','offer','zone','aq','cause','flags'],data,r[1:11]+[r[12]]):
     if a!=b:diff[name]+=1
    if int(r[11])!=rn:diff['source_row']+=1
   elif k in ref:diff['excluded_in_cache']+=1
 need(not diff and counts['eligible']==len(ref),'Divergence source/cache : '+str(dict(diff)))
 return dict(counts),last
