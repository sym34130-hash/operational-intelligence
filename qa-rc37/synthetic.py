# Reduced BIFF12 streams solely for exercising both readers. Never open in Excel.
import zipfile,struct,sys,datetime as dt,json
from pathlib import Path
sys.path[:0]=['site/factu','site/liv']
from factu_import import XLSB
from browser_engine import lite_expected_fields,load_model
from site2f import encode_snapshot,calculate_candidate
from group_reference import extract_reference
P=lambda x:struct.pack('<I',x)
def rec(t,data=b''):
 n=len(data);b=t.to_bytes(1 if t<128 else 2,'little')
 while n>127:b+=bytes([128+n%128]);n>>=7
 return b+bytes([n])+data
def sheet(rows):
 b=rec(0x181)+rec(0x194,P(0)+P(max(rows)-1)+P(0)+P(110))+rec(0x191)
 for i,row in sorted(rows.items()):
  b+=rec(0,P(i-1)+bytes(21))
  for col,v in sorted(row.items()):
   if v is None or v=='':continue
   head=P(col)+P(0)
   b+=rec(8,head+P(len(v))+v.encode('utf-16le')) if isinstance(v,str) else rec(5,head+struct.pack('<d',v))
 return b+rec(0x192)+rec(0x182)

def wide(s):return P(len(s))+s.encode('utf-16le')
out=Path('synthetic');out.mkdir(exist_ok=True)
for t in ('factu','liv'):
 liv=t=='liv'
 sheets=['BDD'+t,'Traitement KO']
 wb=rec(0x183)+rec(0x18f)+b''.join(rec(0x19c,P(0)+P(i)+wide('rId'+str(i))+wide(v)) for i,v in enumerate(sheets,1))+rec(0x190)+rec(0x184)
 rels='<Relationships>'+''.join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.bin"/>' for i in [1,2])+'</Relationships>'
 files={'xl/workbook.bin':wb,'xl/_rels/workbook.bin.rels':rels}
 main=dict(enumerate(json.loads(Path('site/liv/source_headers.json').read_text()))) if liv else {i:'Header'+str(i) for i in range(56)}
 if not liv:main.update({29:'N° Position',48:'Nb Pos. OTIF'})
 hdr={i:{} for i in range(1,18)}
 if liv:
  hdr[1][16]='LIV-SITE-2F-RC1';hdr[2][16]='PRET';hdr[3][16]=46024
  hdr[6].update({0:'Position',28:'Position',35:'Position snapshot'})
  for i in range(2,11):hdr[i].update({18:'Service'+str(i),20:'CAT'+str(i),21:'Action'+str(i)})
 else:
  hdr[1][21]='FCC-FACTU-LITE-NEUF-1';hdr[2][21]='PRET'
  hdr[6].update({i:'KO'+str(i) for i in range(20)});hdr[6][0]='N° Position'
  for i in range(2,11):hdr[i][23]='Service'+str(i)
  for i in range(2,18):hdr[i].update({25:i-1,26:'Action'+str(i),27:'Oui'})
 for case in ['one','clean','bad','multi','changed','dup','missing','invalid','pending','empty','archive']:
  spec={'one':'K','clean':'OO','bad':'KK','multi':'KOKOKK','changed':'KOKOKK','dup':'KO','missing':'K','invalid':'K','pending':'OW','empty':'W','archive':'OK'}[case]
  tr={i:dict(r) for i,r in hdr.items()};rows={1:main};n=neu=0
  for i,s in enumerate(spec):
   d=dt.date.fromisoformat(['2025-12-29','2026-01-02','2026-01-04','2026-03-01','2026-03-02','2026-03-03'][i])
   serial=(d-dt.date(1899,12,30)).days
   k='0000'+str(0 if case in ('dup','archive') else i);ok=int(s=='O');w=s=='W';old=case in ('dup','archive') and i==0
   if case=='missing':k=''
   a='004P' if i!=5 else '001A'
   r={1:d.isocalendar().week,2:d.year*100+d.month,5:a if liv else '0058',9:'0058' if liv else a,11:'Test',12:'C',13:'G',15:'E',16:'Exp',17:'FR33' if i!=5 else 'FR31',20:'D',21:'Dest',24:'FR33' if i!=5 else 'FR31',25:'330',26:'Ville',27:'Zone',28:'V1',29:k,31:'F',32:'A',33:serial,37:serial,38:serial,42:None if w else 'OK' if ok else 'RC',43:None if w or ok else 'QUALITE',44:1,45:ok,46:1,47:ok,48:None if w else ok}
   if case=='invalid':r[48]=1
   rows[2+i]=r
   neutral=int(case=='changed' and i==4)
   if liv:
    if old:r[51]='Doublon historique'
    elif w:r[51]='En attente'
    else:r.update({50:ok,51:'OK',52:neutral,53:ok+neutral,54:'' if ok else 'QUALITE',55:'OK' if neutral else 'À qualifier'})
   if old or w or ok:continue
   n+=1;neu+=neutral;u=tr.setdefault(6+n,{})
   q=['Client' if neutral else 'À qualifier',None,'Oui' if neutral else 'Non','OK' if neutral else 'À qualifier']
   raw=[r.get(c) for c in range(50)]
   if liv:
    u.update(enumerate([k,a,'V1','Exp','RC','QUALITE']+q));u.update(enumerate([k]+q[:3],28));u[35]=k;u.update(enumerate(map(encode_snapshot,raw),36))
   else:
    u.update(enumerate(lite_expected_fields(raw)+q+[neutral]));u.update(enumerate(raw,52))
  if liv:
   for j,v in {4:n,5:len(spec),6:len(spec)-spec.count('W')-int(case in ('dup','archive')),7:n,8:neu,9:0,10:spec.count('W'),11:int(case in ('dup','archive')),12:0,13:0,15:len(spec)+1}.items():tr[j][16]=v
  else:tr[4][21]=len(spec);tr[5][21]=n
  path=out/(t+'-'+case+'.xlsb')
  with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
   for key,b in files.items():z.writestr(key,b)
   z.writestr('xl/sharedStrings.bin',rec(0x19f,bytes(8))+rec(0x1a0))
   z.writestr('xl/worksheets/sheet1.bin',sheet(rows));z.writestr('xl/worksheets/sheet2.bin',sheet(tr))
