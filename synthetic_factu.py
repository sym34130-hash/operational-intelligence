"""Synthetic BIFF12 fixture for the exact read-only Factu importer; no real records."""
import struct, zipfile
from datetime import date
from pathlib import Path
U=lambda n:struct.pack('<I',n)
def ws(s):return U(len(s.encode('utf-16le'))//2)+s.encode('utf-16le')
def rec(t,b=b''):
    head=bytes([t]) if t<128 else bytes([(t&127)|128,t>>8])
    n=len(b); sz=bytearray()
    while n>=128:sz.append((n&127)|128);n>>=7
    sz.append(n)
    return head+sz+b
def sheet(rows):
    out=[rec(0x191)]
    for i,r in sorted(rows.items()):
        out.append(rec(0,U(i-1)))
        for k,v in sorted(r.items()):
            if v is None:continue
            out.append(rec(6 if isinstance(v,str) else 5,U(k)+U(0)+(ws(v) if isinstance(v,str) else struct.pack('<d',v))))
    return b''.join(out+[rec(0x192)])
def build(path,invalid=False,wide=False):
    names=['BDDfactu','Traitement KO']
    bdd={1:{i:('N° Position' if i==29 else 'Nb Pos. OTIF' if i==48 else 'BDD '+str(i)) for i in range(56)}}
    ko={1:{21:'FCC-FACTU-LITE-NEUF-1'},2:{21:'PRET'},4:{21:7},5:{21:3},6:{i:('N° Position' if i==0 else 'KO '+str(i)) for i in range(20)}}
    for i in range(2,18):
        ko.setdefault(i,{})[25]=i-1
        if i<=10:ko[i][23]='Service '+str(i-1)
    ko[2][26]='Action fictive';ko[2][27]='Oui'
    data=[('2026-01-05',0,'Ponctualité Heure','A','FR47'),('2026-01-05',1,'','A','FR47'),('2026-01-12',0,'Qualité','A','FR33'),('2026-01-12',1,'','B','FR33'),('2026-02-02',0,'Ponctualité Jour','B','FR47'),('2026-02-02',1,'','B','FR47'),('2026-02-02',None,'','B','FR47')]
    if wide:data=[('2026-01-05' if i<2 else '2026-01-26' if i<4 else '2026-03-02',*row[1:]) for i,row in enumerate(data)]
    j=7
    for i,(ds,state,motif,g,dep) in enumerate(data,1):
        d=date.fromisoformat(ds);serial=(d-date(1899,12,30)).days
        r={1:d.isocalendar().week,2:d.year*100+d.month,5:'0058',9:'Agence '+g,11:'Client '+g,12:'C'+g,13:'Groupe '+g,15:'Expéditeur '+g,16:'E'+g,20:'D'+g,21:'Destinataire '+g,24:dep,26:'Ville fictive',29:f'P{i:02d}',33:serial,34:serial,38:serial,42:'OK' if state==1 else 'RC' if state==0 else '',43:motif,44:1,45:int(state==1),46:int(state==1),47:int(state==1),48:state}
        bdd[i+1]=r
        if state==0:
            k=ko.setdefault(j,{})
            k.update({a:r.get(b) for a,b in enumerate((29,16,20,21,24,26,9,42,43))})
            k.update({9:'Client' if i==3 else 'STEF Agen' if i==5 else 'À qualifier',10:'Service 1' if i==5 else '',11:'Oui' if i==3 else 'Non',12:'À qualifier' if i==1 else 'OK',13:int(i==3)})
            if i==5:k.update({15:'Action fictive',17:'MT',18:'Oui'})
            k.update({52+a:r.get(a) for a in range(50)})
            j+=1
    if invalid:ko[7][13]=1
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('xl/workbook.bin',b''.join(rec(0x19c,U(0)+U(0)+ws('rId'+str(i))+ws(n)) for i,n in enumerate(names,1)))
        z.writestr('xl/_rels/workbook.bin.rels','<Relationships>'+''.join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.bin"/>' for i in (1,2))+'</Relationships>')
        z.writestr('xl/sharedStrings.bin',b'')
        z.writestr('xl/worksheets/sheet1.bin',sheet(bdd));z.writestr('xl/worksheets/sheet2.bin',sheet(ko))
if __name__=='__main__':build(Path('synthetic.xlsb'))
