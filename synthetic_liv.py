"""Synthetic BIFF12 fixture, no real records. Independent expected Liv counts."""
import struct, zipfile, json
from pathlib import Path
ROOT=Path(__file__).parent
U=lambda n:struct.pack('<I',n)
def ws(s):return U(len(s.encode('utf-16le'))//2)+s.encode('utf-16le')
def rec(t,b=b''):
    head=bytes([t]) if t<128 else bytes([(t&127)|128,t>>8]); n=len(b); sz=bytearray()
    while n>=128:sz.append((n&127)|128);n>>=7
    sz.append(n);return head+sz+b

def sheet(rows):
    width=max(c for row in rows.values() for c in row)
    out=[rec(0x194,U(0)+U(max(rows)-1)+U(0)+U(width-1)),rec(0x191)]
    for i,r in sorted(rows.items()):
        out.append(rec(0,U(i-1)))
        for k,v in sorted(r.items()):
            if v is None:continue
            if isinstance(v,str):out.append(rec(8,U(k-1)+U(0)+ws(v)))
            elif isinstance(v,bool):out.append(rec(4,U(k-1)+U(0)+bytes([v])))
            else:out.append(rec(5,U(k-1)+U(0)+struct.pack('<d',v)))
    return b''.join(out+[rec(0x192)])

def build(path,invalid=False,trips=15,week_span=4):
    assert trips>=5
    hdr=json.loads((ROOT/'site/liv/source_headers.json').read_text()); b={1:dict(enumerate(hdr,1))}; ko={}; records=[]; neu=0
    def raw(i,j,kind,key=None):
        v=[None]*50;v[29]=key or f'SYNTH-{i:04d}-{j}';v[5]='0058' if i%5==0 else 'AGENCE-A' if i%2 else 'AGENCE-B';v[9]=v[5];v[16]='Expediteur fictif '+str(i%3);v[15]='E'+str(i%3);v[17]='FR33' if j==1 else ('FR33' if i%2 else 'FR44') if j==2 else (None if i%3==0 else 'BE90' if i%3==1 else 'FR44');v[20]='DEST-'+str(i%7);v[21]='Destinataire fictif '+str(i%7);v[24]='FR00';v[25]='000';v[26]='VILLE FICTIVE';v[27]='Local';v[28]=f'VOYAGE-{i:04d}';v[31]='FR';v[32]='Open';v[37]=46331+7*(i%week_span);v[44:49]=[1,1,1,1,1];v[42]='OK';v[43]='Aucun';
        if kind=='hour':v[46:49]=[0,0,0];v[43]='Ponctualité Heure'
        if kind=='quality':v[42]='OR';v[48]=0
        if kind=='waiting':v[42]=None;v[48]=None
        if kind=='zone':v[27]='Hors zone'
        return v
    def put(v,d):b[len(b)+1]=dict(enumerate(v+d,1))
    for i in range(1,trips+1):
        put(raw(i,1,'ok'),[1,'OK',0,1,None,None])
        for j,kind,cause in [(2,'hour','PONCTUALITE HEURE'),(3,'quality','AUCUN')]:
            v=raw(i,j,kind);key=v[29];n=int(kind=='quality' and i%3==0);neu+=n
            resp,service,neutral,ctrl=('Client','','Oui','OK') if n else ('À qualifier','','Non','À qualifier')
            action='Action fictive' if n else '';cat='CAT01' if n else ''
            put(v,[0,'OK',n,n,cause,ctrl]); records.append((v,key,cause,resp,service,neutral,ctrl,action,cat))
    put(raw(1,4,'zone'),[None,'Hors zone',None,None,None,None]);put(raw(1,5,'waiting'),[None,'En attente',None,None,None,None]);put(raw(1,6,'ok','DUPLICATE-SYNTH'),[None,'Doublon historique',None,None,None,None]);put(raw(1,7,'waiting','DUPLICATE-SYNTH'),[None,'En attente',None,None,None,None])
    meta={1:'LIV-SITE-2F-RC1',2:'PRET',3:46358.5,4:len(records),5:3*trips+4,6:3*trips,7:len(records),8:neu,9:1,10:2,11:1,12:3,13:0,15:len(b),17:0};ko={i:{17:v} for i,v in meta.items()}
    for i in range(2,11):ko.setdefault(i,{}).update({19:'Service fictif '+str(i-1),21:f'CAT{i-1:02}',22:'Type fictif '+str(i-1),23:'Oui'})
    for i,(entry,kind,retrace) in enumerate(zip(records[:3],['MT','MP','MT'],['Oui','Non','']),2):ko.setdefault(i,{}).update({25:entry[1],26:kind,27:retrace})
    ko.setdefault(6,{}).update({1:'Position',29:'Position',36:'Position snapshot'})
    for i,(v,k,cause,resp,svc,neutral,ctrl,act,cat) in enumerate(records,7):
        mt=['MT','Oui'] if i==7 else ['MP','Non'] if i==8 else ['MT',''] if i==9 else ['','']; visible=[k,v[5],v[28],v[16],v[42],cause,resp,svc,neutral,ctrl,act,'Type fictif 1' if cat else '','',*mt]
        snaps=['E:' if x is None else 'S:'+x if isinstance(x,str) else x for x in v]
        ko.setdefault(i,{}).update({**dict(enumerate(visible,1)),29:k,30:resp,31:svc,32:neutral,33:act,34:cat,36:k,**dict(enumerate(snaps,37))})
    if invalid:ko[7][37]='S:changed'
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        names=['BDDliv','Traitement KO'];z.writestr('xl/workbook.bin',b''.join(rec(0x19c,U(0)+U(i)+ws('rId'+str(i))+ws(n)) for i,n in enumerate(names,1))+rec(0x190));z.writestr('xl/_rels/workbook.bin.rels','<Relationships>'+''.join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.bin"/>' for i in (1,2))+'</Relationships>');z.writestr('xl/sharedStrings.bin',rec(0x19f,U(0)+U(0))+rec(0x1a0));z.writestr('xl/worksheets/sheet1.bin',sheet(b));z.writestr('xl/worksheets/sheet2.bin',sheet(ko))
    return {'eligible':3*trips,'ko':2*trips,'neutralized':neu,'remaining':2*trips-neu,'source':3*trips+4,'trips':trips}
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('path',type=Path);p.add_argument('--trips',type=int,default=15);a=p.parse_args();print(json.dumps(build(a.path,trips=a.trips)))
