#!/usr/bin/env python3
"""Read-only XLSB importer for the observed Factu workbook (BIFF12 records).
No Excel macro execution, no formula evaluation by Excel, no network. Values are cached.
Unknown non-cell records skipped; unsupported cell layouts rejected.
"""
import argparse, csv, collections, datetime as dt, hashlib, json, math, os, struct, subprocess, sys, tempfile, time, zipfile
import re
from pathlib import Path
from xml.etree import ElementTree as ET
U=struct.Struct('<I').unpack_from; I=struct.Struct('<i').unpack_from; D=struct.Struct('<d').unpack_from

# A run starts on a proven BIFF12 record boundary and contains only complete
# 12-byte shared-string or RK payloads. Cross-block and other records take
# the general path below. Both paths preserve the original type and order.
_SHORT_RUN = re.compile(rb'(?:[\x07\x02]\x0c.{12})+', re.DOTALL).match
_SHORT_CELLS = struct.Struct('<BxI4xI').iter_unpack
_PACK_U = struct.Struct('<I').pack

def records(b):
    p=0; L=len(b)
    while p<L:
        t=b[p];p+=1
        if t&128:
            t|=b[p]<<8;p+=1
            if t&32768:raise ValueError('Record ID > 2 bytes')
        x=b[p];n=x&127;p+=1;s=7
        while x&128:
            if s>21:raise ValueError('Record size overflow')
            x=b[p];p+=1;n|=(x&127)<<s;s+=7
        if p+n>L:raise ValueError('Truncated XLSB record')
        yield t,p,n
        p+=n

def wstr(b,p):
    n=U(b,p)[0];end=p+4+2*n
    if end>len(b):raise ValueError('Invalid XLSB string length')
    return b[p+4:end].decode('utf-16le'),end

class XLSB:
    def __init__(self,path):
        self.z=zipfile.ZipFile(path); self.sheets={}; self.states={}
        wb=self.z.read('xl/workbook.bin')
        rel={x.attrib['Id']:x.attrib['Target'] for x in ET.fromstring(self.z.read('xl/_rels/workbook.bin.rels'))}
        for t,p,n in records(wb):
            if t==0x19c:
                rid,q=wstr(wb,p+8);name,q=wstr(wb,q)
                self.sheets[name]='xl/'+rel[rid];self.states[name]=U(wb,p)[0]
        b=self.z.read('xl/sharedStrings.bin')
        self.sst=[wstr(b,p+1)[0] for t,p,n in records(b) if t==19]
    def close(self):self.z.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
    def cell(self,t,b,p):
        q=p+8
        if t==7:return self.sst[U(b,q)[0]]
        if t in (6,8):return wstr(b,q)[0]
        if t in (5,9):return D(b,q)[0]
        if t==2:
            i=U(b,q)[0];v=I(b,q)[0]>>2 if i&2 else D(b'\0'*4+struct.pack('<I',i&~3))[0]
            return v/100 if i&1 else v
        if t in (4,10):return bool(b[q])
        if t in (3,11):return {'excel_error':b[q]}
        if t==1:return None
        raise ValueError(f'Unsupported cell record {t}')
    def rows(self,name,columns=None,max_row=None):
        # Bounded streaming of BIFF12 records; keep the exact row/cell contract.
        block=1024*1024
        row=-1;v={};started=False
        with self.z.open(self.sheets[name]) as f:
            b=f.read(block);p=0;L=len(b);eof=L<block
            while True:
                if L-p<6 and not eof:
                    more=f.read(block);b=b[p:]+more;p=0;L=len(b);eof=len(more)<block
                if p>=L:break
                t=b[p]
                if started and t in (7,2) and p+14<=L and b[p+1]==12:
                    end=_SHORT_RUN(b,p).end()
                    for kind,c,i in _SHORT_CELLS(b[p:end]):
                        if columns is not None and c not in columns:continue
                        if kind==7:
                            v[c]=self.sst[i]
                        else:
                            if i&2:
                                a=(i-0x100000000 if i>=0x80000000 else i)>>2
                            else:
                                a=D(b'\0'*4+_PACK_U(i&~3))[0]
                            v[c]=a/100 if i&1 else a
                    p=end
                    continue
                p+=1
                if t&128:
                    t|=b[p]<<8;p+=1
                    if t&32768:raise ValueError('Record ID > 2 bytes')
                x=b[p];n=x&127;p+=1;s=7
                while x&128:
                    if s>21:raise ValueError('Record size overflow')
                    x=b[p];p+=1;n|=(x&127)<<s;s+=7
                if p+n>L:
                    if eof:raise ValueError('Truncated XLSB record')
                    amount=max(block,n-(L-p));more=f.read(amount)
                    b=b[p:]+more;p=0;L=len(b);eof=len(more)<amount
                    if n>L:raise ValueError('Truncated XLSB record')
                q=p;p+=n
                if t==0x191:started=True;continue
                if t==0x192:break
                if not started:continue
                if t==0:
                    if row>=0:yield row+1,v
                    row=U(b,q)[0];v={}
                    if max_row is not None and row>=max_row:
                        while f.read(block):pass
                        return
                elif 1<=t<=11 and t!=1:
                    c=U(b,q)[0]
                    if columns is None or c in columns:
                        if t==7:v[c]=self.sst[U(b,q+8)[0]]
                        elif t in (5,9):v[c]=D(b,q+8)[0]
                        elif t==2:
                            i=U(b,q+8)[0]
                            a=I(b,q+8)[0]>>2 if i&2 else D(b'\0'*4+struct.pack('<I',i&~3))[0]
                            v[c]=a/100 if i&1 else a
                        else:v[c]=self.cell(t,b,q)
                elif 12<=t<=18:raise ValueError(f'Unsupported cell record {t}')
            while f.read(block):pass
        if row>=0:yield row+1,v


def text(v):return '' if v is None else str(v)
def number(v):return type(v) in (int,float) and math.isfinite(v)
def key(v):
    if not isinstance(v,str) or not v or v!=v.strip(' ') or any(x in v for x in '*?~'):raise ValueError('Invalid position identifier')
    if not v.isascii():raise ValueError('Non-ASCII ID: VBA uppercase equivalence not validated')
    return v.upper()

def expected_aw(r):
    aq,ar=r.get(42),r.get(43)
    if isinstance(aq,dict) or isinstance(ar,dict):return 'INVALID'
    if text(aq)=='' and text(ar).casefold() in ('aucun',''):return 'PENDING'
    # Formula equality in Excel is case-insensitive; fast VBA validator additionally expects literal OK.
    return int(all(number(r.get(i)) and r[i]==1 for i in (45,46,47)) and text(aq).upper()=='OK')

def cached_status(r):
    aw,aq,ar=r.get(48),r.get(42),r.get(43)
    if any(isinstance(v,dict) for v in (aw,aq,ar)):return 'INVALID'
    waiting=text(aq)=='' and (text(ar)=='' or text(ar).casefold()=='aucun')
    if waiting:return 'PENDING' if aw in (None,'') else 'INVALID'
    if not number(aw) or aw not in (0,1) or (aw==1 and text(aq)==''):return 'INVALID'
    return int(aw)

def qualification(r,services):
    resp,svc,answer=map(text,(r.get(9),r.get(10),r.get(11)))
    valid=answer in ('Oui','Non') and resp in ('Client','STEF Agen','Réseau','À qualifier')
    valid=valid and ((svc in services) if resp=='STEF Agen' else svc=='') and (answer!='Oui' or resp=='Client')
    state='INCOHÉRENT' if not valid else 'À qualifier' if resp=='À qualifier' else 'OK'
    return state,int(valid and resp=='Client' and answer=='Oui')

def run(path,skilldir=None,progress=False):
    t=time.perf_counter(); fingerprint=hashlib.file_digest(open(path,'rb'),'sha256').hexdigest()
    with XLSB(path) as x:
        required={'BDDfactu','Traitement KO','Menu','Diagnostic','Pilote','Impact réseau','Historique','__FACTU_SESSION'}
        if not required<=x.sheets.keys():raise ValueError('Required sheet missing')
        menu=dict(x.rows('Menu',max_row=27)); services=[text(menu.get(i,{}).get(10)) for i in range(19,28)]
        if len(set(services))!=9 or not all(services):raise ValueError('Services reference not readable')
        # Full row decoding, no mutation or data export. Keep only the fields needed for scoped audit and joins.
        prof=collections.Counter(); errors=collections.Counter(); types=collections.defaultdict(collections.Counter); raw=0;missing_key=0;bad_key=0;dup=0; winners={};header=None;empty=0;invalid=collections.Counter()
        for row,r in x.rows('BDDfactu'):
            if row==1:
                header=[r.get(c) for c in range(56)]
                if header[29]!='N° Position' or header[48]!='Nb Pos. OTIF' or len(set(header))!=56 or any(not isinstance(h,str) or not h for h in header):raise ValueError('Unexpected BDD schema')
                continue
            if not any(v not in (None,'') for c,v in r.items() if c<50):empty+=1;continue
            raw+=1
            for c,v in r.items():
                if v not in (None,''):
                    prof[c]+=1;types[c][type(v).__name__]+=1
                if isinstance(v,dict):errors[c]+=1
            pid=r.get(29)
            if pid in (None,''):missing_key+=1;continue
            try:k=key(pid)
            except ValueError:bad_key+=1;continue
            if k in winners:dup+=1
            state=cached_status(r); calc=expected_aw(r)
            # Keep source references to compare across scopes; no identifiers emitted.
            winners[k]=(row,pid,state,calc,r.get(50),r.get(52),r.get(53),r.get(42),r.get(43),r.get(33),r.get(5),r.get(44),r.get(45),r.get(46),r.get(47),r.get(1),r.get(2),r.get(11),r.get(13),r.get(15),r.get(9),r.get(20))
        if progress:print(f'BDD scanned: {raw} lines',file=sys.stderr,flush=True)
        status=collections.Counter(str(v[2]) for v in winners.values());calcstatus=collections.Counter(str(v[3]) for v in winners.values()); formula_diff=sum(v[2]!=v[3] for v in winners.values());
        for v in winners.values():
            if v[2] not in (0,1):continue
            if v[10]!='0058':invalid['agency']+=1
            if not number(v[11]) or v[11]!=1:invalid['volume']+=1
            if any(not number(w) or w not in (0,1) for w in v[12:15]):invalid['binary_flags']+=1
            if any(not isinstance(w,str) or not w for w in v[17:20]):invalid['required_dimensions']+=1
            if any(w is not None and not isinstance(w,str) for w in v[20:22]):invalid['optional_ID_type']+=1
            if not number(v[9]) or not 0<v[9]<2958466:invalid['pickup_date']+=1
            else:
                d=dt.date(1899,12,30)+dt.timedelta(days=int(v[9]));jan=dt.date(d.year,1,1);week=1+((d-jan).days+(jan.weekday()+1)%7)//7
                if v[15] not in (d.isocalendar().week,week):invalid['week']+=1
                if v[16]!=d.year*100+d.month:invalid['month']+=1
        qh=None;qs={};qdups=0;qbad=0;qraw=0;qfields=collections.Counter();qstates=collections.Counter();qstate_diff=0;qn_diff=0;qdetail={};marker={}
        for row,r in x.rows('Traitement KO'):
            if row<=4:marker[str(row)]=r.get(23)
            if row==6:
                qh=[r.get(c) for c in range(20)]
                if not all(isinstance(h,str) and h for h in qh) or len(set(qh))!=20:raise ValueError('Unexpected KO schema')
                continue
            if row<7 or not any(v not in (None,'') for c,v in r.items() if c<20):continue
            qraw+=1
            try:k=key(r.get(0))
            except ValueError:qbad+=1;continue
            if k in qs:qdups+=1
            qs[k]=r
            for c in (9,10,11,15,16,17,18,19):
                if r.get(c) not in (None,''):qfields[c]+=1
            state,neu=qualification(r,services);qstates[state]+=1
            qstate_diff+=int(text(r.get(12))!=state);qn_diff+=int(r.get(13)!=neu)
        ko={k for k,v in winners.items() if v[2]==0};qkeys=set(qs);matched=ko&qkeys
        neutral=sum(qualification(qs[k],services)[1] for k in matched);incoherent=sum(qualification(qs[k],services)[0]=='INCOHÉRENT' for k in matched)
        exact_id_mismatch=sum(winners[k][1]!=qs[k].get(0) for k in matched)
        cache_final_diff=sum(v[6]!=(v[2]+(qualification(qs[k],services)[1] if k in matched else 0)) for k,v in winners.items() if v[2] in (0,1) and v[6] not in (None,''))
        cache_derived_initial_missing=sum(v[4] in (None,'') for v in winners.values() if v[2] in (0,1))
        reference_session=dict(x.rows('__FACTU_SESSION',max_row=1))[1]
        ui={}
        for s in ('Menu','Diagnostic','Pilote','Impact réseau','Historique','__FACTU_MOTEUR'):
            rr=dict(x.rows(s,max_row=15));ui[s]=[v for r in rr.values() for v in r.values() if isinstance(v,str) and any(t in v.upper() for t in ('OBSOLET','NON VALIDE','INDISPONIBLE','A ACTUALISER'))]
        # Use provided skills on deliberately scoped CSV projections in an ephemeral directory.
        skill_results={}
        if skilldir:
            with tempfile.TemporaryDirectory(prefix='factu_audit_') as td:
                td=Path(td);ref=td/'cache.csv';cand=td/'recompute.csv';keys=td/'positions.csv'
                for file,field in ((ref,2),(cand,3)):
                    with file.open('w',encoding='utf-8',newline='') as f:
                        w=csv.writer(f);w.writerow(['Position','Statut']);w.writerows((k,v[field]) for k,v in winners.items())
                with keys.open('w',encoding='utf-8',newline='') as f:
                    w=csv.writer(f);w.writerow(['Position']);w.writerows((k,) for k in winners)
                for nm,cmd,output in [('audit',[str(Path(skilldir)/'audit.py'),str(keys),'--key','Position'],td/'audit.json'),('compare',[str(Path(skilldir)/'compare.py'),str(ref),str(cand),'--key','Position','--fields','Statut'],td/'compare.json')]:
                    cp=subprocess.run([sys.executable,*cmd,'--out',str(output)],capture_output=True,text=True)
                    skill_results[nm]={'exit_code':cp.returncode,'result':json.loads(output.read_text()) if output.exists() else None}
        n=status['0']+status['1']; k=status['0']; ok=status['1'];
        result={'source_sha256':fingerprint,'sheets':list(x.sheets),'sheet_states':x.states,'source_rows':raw,'blank_or_format_only_rows':empty,'missing_position_rows':missing_key,'invalid_position_rows':bad_key,'duplicate_extra_rows':dup,'unique_positions':len(winners),'cached_status_counts':dict(status),'recomputed_status_counts':dict(calcstatus),'cached_vs_formula_diff':formula_diff,'source_validation_exceptions':dict(invalid),'column_profile':[{'index':c+1,'header':header[c],'nonempty':prof[c],'empty':raw-prof[c],'types':dict(types[c]),'excel_errors':errors[c]} for c in range(56)],'ko_headers':qh,'ko_rows':qraw,'ko_duplicate_extra_rows':qdups,'ko_invalid_keys':qbad,'ko_missing_qualifications':len(ko-qkeys),'ko_orphan_qualifications':len(qkeys-ko),'ko_matched':len(matched),'ko_exact_id_mismatch':exact_id_mismatch,'ko_editable_field_nonempty':{qh[c]:qfields[c] for c in (9,10,11,15,16,17,18,19)},'ko_qualification_status_counts':dict(qstates),'ko_control_mismatch':qstate_diff,'ko_neutralization_mismatch':qn_diff,'neutralizations_recomputed_matched':neutral,'ko_incoherent_matched':incoherent,'cached_final_mismatch_nonblank':cache_final_diff,'cached_initial_missing_eligible':cache_derived_initial_missing,'eligible':n,'initial_ok':ok,'initial_ko':k,'initial_otif_pct':100*ok/n if n else None,'final_otif_provisional_pct':100*(ok+neutral)/n if n and not incoherent and len(matched)==k else None,'remaining_ko_provisional':k-neutral if len(matched)==k else None,'ko_state_marker':marker,'session_cached_counts':{'eligible':reference_session.get(1),'ko':reference_session.get(2),'raw':reference_session.get(4),'pending':reference_session.get(9)},'ui_freshness':ui,'service_count':len(services),'skills':skill_results,'elapsed_seconds':round(time.perf_counter()-t,3),'source_unchanged':hashlib.file_digest(open(path,'rb'),'sha256').hexdigest()==fingerprint}
        return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('--out',required=True);p.add_argument('--skills-dir');a=p.parse_args();out=Path(a.out)
    if out.resolve()==Path(a.source).resolve():raise ValueError('Output equals source')
    result=run(a.source,a.skills_dir,True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k not in ('column_profile','ui_freshness','skills')},ensure_ascii=False,indent=2))
