"""Read canonical applied and draft fields separately. No edits to Excel."""
from collections import Counter
from raw_rules import need,txt

def valid(r,s,n,services):return n in ('Oui','Non') and (n!='Oui' or r=='Client') and ((r=='STEF Agen' and bool(s) and services.count(s)==1) or (r in ('Client','Réseau','À qualifier') and not s))
def control(r,s,n,services):return ('À qualifier' if r=='À qualifier' else 'OK') if valid(r,s,n,services) else 'INCOHÉRENT'
def has_action(v):return bool(v.translate(str.maketrans('\t\r\n\xa0\u202f','     ')).strip(' '))
def neutral(v):return int(v[0]=='Client' and v[2]=='Oui')
def mtpair(t,r):return (t in ('MT','MP') and r in ('','Oui','Non')) or (not t and not r)
def read(w,keys,check,verify_summaries=True):
 a={};draft={};cats={};services=[];catalog={};expected_n=None
 with w.get_sheet('Diagnostic') as s:
  for rr in s.rows(sparse=True):
   rn=rr[0].r+1;v={c.c+1:txt(c.v) for c in rr if c.v is not None};get=lambda i:v.get(i,'')
   if rn==2:expected_n=int(get(82))
   if 2<=rn<=10:
    if get(97):services.append(get(97))
    if get(154):catalog[get(154)]=get(155)
   if rn<61 or not get(21):continue
   k=get(21);need(k==get(82) and k not in a,'Registre canonique/appliqué incohérent');av=[get(i) for i in range(83,87)];need(valid(*av[:3],services),'Qualification appliquée invalide');a[k]=av;draft[k]=[get(i) for i in [27,28,29,31,133,134]];cats[k]=get(137)
 check('KO registre canonique',len(a),expected_n);need(set(a)==keys,'Clés KO/appliquées divergentes')
 q={};mt={};qm={};projection_diff=0;mtcount=0
 with w.get_sheet('Qualification KO') as s:
  # count is stored at U12, so collect sparse store rows before count is read
  for rr in s.rows(sparse=True):
   rn=rr[0].r+1;v={c.c+1:txt(c.v) for c in rr if c.v is not None};get=lambda i:v.get(i,'')
   if rn<61:qm.update({(rn,c.c+1):c.v for c in rr if c.v is not None})
   if rn>=2 and get(22):
    k=get(22);pair=[get(23),get(24)];need(k not in mt and mtpair(*pair),'Registre MT/MP invalide');mt[k]=pair
   if rn<61 or not get(1):continue
   k=get(1);need(k not in q and k in a,'Registre visible incohérent');q[k]=[get(i) for i in range(7,16)];projection_diff+=q[k][:3]+q[k][4:7]!=draft[k]
 check('Projection saisies',projection_diff,0);check('Taille MT/MP',len(mt),int(qm.get((12,21),0)));need(set(q)==keys,'Projection KO incomplète')
 pending=0;matrix=Counter();mts=Counter();respons=Counter();svcs=Counter();status_diff=0;mt_diff=0
 for k,av in a.items():
  qq=q[k];pending+=qq[:3]+[qq[4]]!=av;status_diff+=qq[3]!=control(*qq[:3],services);mt_diff+=qq[7:9]!=mt.get(k,['','']);respons[av[0]]+=1
  if av[0]=='STEF Agen':svcs[av[1]]+=1
  if has_action(av[3]):
   cat=catalog.get(cats[k],cats[k]);need(cat in list(catalog.values())+['Non renseigné'],'Catégorie appliquée inconnue');matrix[(cat,av[0])]+=1
  else:need(not cats[k],'Catégorie sans action appliquée')
  if qq[7]:mts[(qq[7],qq[8])]+=1
 check('Statuts de contrôle des saisies',status_diff,0);check('Projection MT/MP',mt_diff,0)
 if verify_summaries:
  for i,who in enumerate(['Client','Réseau','STEF Agen','À qualifier'],24):check('Responsabilité '+who,respons[who],qm[i,4])
  for i in range(32,41):
   name=qm.get((i,1))
   if name:check('Service '+name,svcs[name],qm[i,4])
  for i in range(45,55):
   cat=qm[i,1]
   for c,who in enumerate(['Client','STEF Agen','Réseau','À qualifier'],4):check('Matrice '+cat+' / '+who,matrix[cat,who],qm[i,c])
  for c,typ in enumerate(['MT','MP'],11):
   for i,st in enumerate(['Oui','Non',''],46):check('Retrace '+typ+' '+(st or 'inconnu'),mts[typ,st],qm[i,c])
   total=sum(mts[typ,x] for x in ('Oui','Non',''));check('Total '+typ,total,qm[45,c]);check('Taux '+typ,mts[typ,'Oui']/total if total else None,qm.get((49,c)))
 return q,qm,a,{k:catalog.get(v,v) for k,v in cats.items() if v},list(catalog.values()),services,pending,len(mt)
