#!/usr/bin/env python3
"""Read-only dashboard bridge for the candidate 2-sheet LIV workbook.
Reference test independently rebuilds source and compares V0.5, without pretending to execute VBA.
"""
from pathlib import Path
import hashlib, json, time
from collections import Counter
from functools import lru_cache
from operator import itemgetter
from datetime import datetime,timedelta
from decimal import Decimal,InvalidOperation
import pyxlsb
from raw_rules import calc,txt,dim,need
from qualifications import valid,control,neutral,has_action,mtpair,read
ROOT=Path(__file__).parent

def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
 return h.hexdigest()

def groupnorm(x):return txt(x).replace('\xa0',' ').strip(' ').upper()
def locnorm(x):
 s=groupnorm(x)
 if 0<len(s)<3:
  try:
   if Decimal(s).is_finite():s=('000'+s)[-3:]
  except InvalidOperation:pass
 return s
GROUPS={}
EXPECTED_GROUP_HASH='e5a2db4acb721e6c12e872047e1d20a8c9b55b497ef7b943f43562d6f2801c95'
def configure_groups(raw):
 global GROUPS
 need(hashlib.sha256(raw).hexdigest()==EXPECTED_GROUP_HASH,'Référentiel Liv intégré non reconnu : utiliser le classeur Liv validé.')
 entries=json.loads(raw)
 need(isinstance(entries,list) and all(isinstance(a,list) and len(a)==4 and all(isinstance(v,str) for v in a) for a in entries),'Référentiel invalide')
 groups={tuple(a[:3]):a[3] for a in entries}
 need(len(groups)==len(entries),'Référentiel dupliqué')
 GROUPS=groups

def _group(ident,nm,country,postcode,town):
 ident,nm,town=map(groupnorm,(ident,nm,town));geo=groupnorm(country)+'/'+locnorm(postcode)+'/'+town
 name=GROUPS.get((ident,geo,nm))
 if name:return 'B:'+name,name+' - '+town
 if ident not in ('','000000','0'):return f'I:{len(ident)}:{ident}|{geo}',(nm or ident)+' - '+town
 if nm and town:return f'N:{len(nm)}:{nm}|{geo}',nm+' - '+town+' (sans code)'
 return None

def group(v,k,lookup=_group):
 # Unidentified recipients must keep their own per-position key.
 result=lookup(v[20],v[21],v[24],v[25],v[26])
 if result is not None:return result
 return 'P:'+k,'Destinataire non identifie - '+k

def sparse(w,s,dense=0):
 with w.get_sheet(s) as sh:
  from fast_sparse import Worksheet,values
  if type(sh) is Worksheet:
   yield from values(sh,dense)
  else:
   for rr in sh.rows(sparse=True):
    if dense:
     row=[None]*dense
     for c in rr:
      if c.c<dense:row[c.c]=c.v
    else:row={c.c+1:c.v for c in rr if c.v is not None}
    yield rr[0].r+1,row

def source_rows(w,check_derived=False):
 """Native LIV selects last physical occurrence; do not fall back if latest excluded."""
 latest={};physical=0;last=1;header=None
 # Reuse derived dates and recipient labels only for this import. Typed keys
 # distinguish text, numbers and booleans. Never memoize identity fallbacks.
 lookup=lru_cache(maxsize=16384,typed=True)(_group);calendar={}
 for rn,d in sparse(w,'BDDliv',56):
  if rn==1:
   header=d[:50];need(header==json.loads((ROOT/'source_headers.json').read_text()),'En-têtes LIV différents');continue
  if d[29] in ('',None) and not any(x not in ('',None) for x in d[:50]):
   if check_derived:need(not any(x not in ('',None) for x in d[50:56]),'Ancienne ligne dérivée')
   continue
  v=d[:50];need(isinstance(v[29],str) and v[29].strip(' '),'Clé source non texte ou vide');k=v[29].strip(' ').upper()
  if check_derived and k in latest:need(latest[k][2][1]=='Doublon historique','Ancien doublon non marqué')
  latest[k]=(rn,v,d[50:56]);physical+=1;last=rn
 need(header is not None and physical>0,'BDD vide')
 rows=[];ko_raw={};derived={};counts=Counter({'hors_zone':0,'attente':0,'eligible':0});dups=physical-len(latest)
 for k,(rn,v,dv) in reversed(latest.items()): # dict preserves first insertion, so explicitly sort below
  key,kind,data=calc(v,calendar);need(key==k,'Clé incohérente');counts[kind]+=1
  if kind!='eligible':
   if check_derived:need(txt(dv[1])==('Hors zone' if kind=='hors_zone' else 'En attente') and all(x in ('',None) for x in dv[:1]+dv[2:]),'Statut exclu divergent')
   continue
  yr,mo,wk,agency,trip,temp,offer,zone,aq,cause,flags=data;g,l=group(v,k,lookup)
  r=[k,yr,mo,wk,agency,trip,temp,offer,zone,aq,cause,str(rn),flags,txt(v[15]).strip(' ').upper(),txt(v[16]).strip(' '),txt(v[20]).strip(' ').upper(),txt(v[21]).strip(' '),g,l,txt(v[17]).strip(' ').upper()]
  rows.append(r)
  if flags[-1]=='0':ko_raw[k]=v
  if check_derived:derived[k]=dv
 lookup.cache_clear()
 rows.sort(key=lambda r:int(r[11]),reverse=True)
 need(rows,'Aucune position éligible : restitution non disponible')
 return rows,ko_raw,derived,{k:v for k,v in counts.items() if v},physical,dups,last

def encode_snapshot(v):
 if v is None:return 'E:'
 if isinstance(v,str):return 'S:'+v
 if isinstance(v,bool):return 'B:'+str(v)
 return v

def eqsnap(s,v):
 e=encode_snapshot(v)
 return s==e or (v is None and s=='S:') # pyxlsb may not distinguish empty cached formula text; native VBA compares exact type.

def exact_counter(v):
 # Technical publication counters must not be silently truncated.
 n=int(v)
 need(not isinstance(v,float) or v==n,'Compteur technique non entier')
 return n

def read2f(w,rows,ko_raw,derived,counts,physical,dups,last):
 need(w.sheets==['BDDliv','Traitement KO'],'Deux feuilles physiques BDDliv et Traitement KO requises')
 q={};ap={};cats={};mt={};services=[];catalog={};meta={};archives=[];snaps=set();snap_count=0;source_fields={r[0]:r for r in rows if r[12][-1]=='0'}
 for rn,d in sparse(w,'Traitement KO'):
  get=lambda c:txt(d.get(c))
  if rn<=17 and 17 in d:meta[rn]=d[17]
  if 2<=rn<=10:
   if get(19):services.append(get(19))
   if get(21):catalog[get(21)]=get(22)
  if rn>=2 and get(25):
   k=get(25);pair=[get(26),get(27)];need(k not in mt and mtpair(*pair),'MT/MP invalide');mt[k]=pair
  if rn>=7 and get(90):archives.append([get(c) for c in range(90,102)])
  if rn<7:continue
  # Visible Excel table can be sorted independently of technical columns. Join by business key.
  if get(29):
   k=get(29);need(k not in ap,'Clé appliquée dupliquée');ap[k]=[get(c) for c in range(30,34)]
   if get(34):cats[k]=get(34)
  if get(36):
   k=get(36);need(k not in snaps and k in ko_raw,'Clé instantané divergente')
   need(all(eqsnap(d.get(c+37),v) for c,v in enumerate(ko_raw[k])),'Instantané KO divergent')
   snaps.add(k);snap_count+=1
  if get(1):
   k=get(1);need(k not in q and k in ko_raw,'Clé KO divergente');q[k]=[get(c) for c in range(7,16)]
   rr=source_fields[k];need([get(c) for c in range(2,7)]==[rr[4],rr[5],txt(ko_raw[k][16]),rr[9],rr[10]],'Projection source KO divergente')
 need(meta.get(17,0) in (0,False),'Système de dates 1904 non couvert par cette passerelle')
 need(meta.get(1)=='LIV-SITE-2F-RC1' and meta.get(2)=='PRET','Classeur non actualisé ou publication incomplète')
 need(len(catalog)==9 and len(set(catalog.values()))==9,'Catalogue invalide')
 need(set(q)==set(ko_raw)==set(ap)==snaps and len(mt)==exact_counter(meta[12]) and len(archives)==exact_counter(meta[13]),'Registre incomplet')
 for k,v in q.items():
  need(valid(*ap[k][:3],services),'Qualification appliquée invalide')
  need(v[3]==control(*v[:3],services),'Statut contrôle divergent')
  need(v[7:9]==mt.get(k,['','']),'MT/MP à synchroniser : actualiser Excel')
  cat=cats.get(k,'');need((bool(cat)==has_action(ap[k][3])) and (not cat or cat in catalog or cat=='Non renseigné'),'Catégorie appliquée invalide')
  if cat:cats[k]=catalog.get(cat,cat)
 neu=sum(neutral(v) for v in ap.values());pending=sum(v[:3]+[v[4]]!=ap[k] for k,v in q.items())
 expected={4:len(q),5:physical,6:len(rows),7:len(q),8:neu,9:counts.get('hors_zone',0),10:counts.get('attente',0),11:dups,12:len(mt),13:len(archives),15:last}
 for i,v in expected.items():need(exact_counter(meta.get(i,-1))==v,'Compteur technique divergent Q'+str(i))
 for r in rows:
  k=r[0];ok=int(r[12][-1]);n=neutral(ap[k]) if not ok else 0;dv=derived[k]
  need(dv[:4]==[ok,'OK',n,ok+n],'Colonnes métier BDD divergentes')
  # BD is saved control at last publication, not live draft control.
  if not ok:need(txt(dv[4])==r[10] and txt(dv[5])==control(*ap[k][:3],services),'Motif/contrôle appliqué divergent')
 stamp=meta[3];need(isinstance(stamp,(float,int)) and 61<=stamp<2958465,'Date technique invalide')
 return q,ap,cats,list(catalog.values()),services,pending,len(mt),stamp,{'snapshots':snap_count,'archives':len(archives),'derived':len(rows)}

def payload(rows,q,ap,cats,catalog,services,pending,counts,physical,stamp,sha,mode='2f',version='0.6'):
 cols=[1,2,3,4,5,6,7,9,10,12,13,14,17,18,8,15,16,19]
 dictionaries=[];indices=[]
 for c in cols:
  vals=sorted(set(map(itemgetter(c),rows)));dictionaries.append(vals);indices.append({v:i for i,v in enumerate(vals)})
 # Same projection, with each column's dictionary bound once.
 (year,month,week,agency,trip,temp,offer,aq,cause,flags,sender_id,sender,
  recipient_key,recipient,zone,dest_id,dest,department)=indices
 coded=[
  [year[v[1]],month[v[2]],week[v[3]],agency[v[4]],trip[v[5]],temp[v[6]],
   offer[v[7]],aq[v[9]],cause[v[10]],flags[v[12]],sender_id[v[13]],sender[v[14]],
   recipient_key[v[17]],recipient[v[18]],v[0] if v[12][-1]=='0' else '',
   zone[v[8]],dest_id[v[15]],dest[v[16]],department[v[19]]]
  for v in rows
 ]
 return dict(dicts=dictionaries,rows=coded,qual=q,applied=ap,categories=cats,catalog=catalog,services=services,pending=pending,raw=counts,date=(datetime(1899,12,30)+timedelta(days=stamp)).isoformat(timespec='minutes'),sourceRows=physical,hash=sha,version=version,mode=mode,checks=0)

def calculate_candidate(path,group_bytes):
 configure_groups(group_bytes)
 path=Path(path);before=digest(path);start=time.perf_counter()
 with pyxlsb.open_workbook(str(path)) as w:
  from structural import check_structure
  check_structure(w,sparse)
  rows,ko_raw,derived,counts,physical,dups,last=source_rows(w,True)
  q,ap,cats,catalog,services,pending,mtN,stamp,checks=read2f(w,rows,ko_raw,derived,counts,physical,dups,last)
 need(before==digest(path),'Source modifiée pendant lecture')
 data=payload(rows,q,ap,cats,catalog,services,pending,counts,physical,stamp,before);data['checks']=5
 return data
