"""Streaming BIFF12 values, equivalent to bundled pyxlsb Worksheet.rows(sparse=True).
Read repeated short records in batches, preserving column checks and sparse blanks.
"""
import re
import struct
from pyxlsb import biff12 as b
from pyxlsb.worksheet import Worksheet
from pyxlsb.stringtable import StringTable
U=struct.Struct('<I').unpack_from
I=struct.Struct('<i').unpack_from
D=struct.Struct('<d').unpack_from
P=struct.Struct('<I').pack
# Shared strings and RK numbers both have a fixed-size 12-byte body.
# Match only consecutive, complete records starting at a known record boundary.
_RUN=re.compile(rb'(?:[\x07\x02]\x0c.{12})+',re.DOTALL).match
_UNPACK=struct.Struct('<BxI4xI').iter_unpack
_BLOCK=262144

def values(sh):
    fp=sh._reader._fp
    fp.seek(sh._data_offset)
    read=fp.read; st=sh._stringtable; width=sh.dimension.c+sh.dimension.w
    if type(st) is StringTable:st=st._strings
    rn=-1; row=None
    data=b'';at=0;limit=0
    while True:
        # Keep the header (up to 8 bytes) and common short records together.
        if at+14>limit:
            data=data[at:]+read(_BLOCK);limit=len(data);at=0
            if not data:raise ValueError('Fin prématurée des données XLSB')
        rid=data[at]
        if (rid==7 or rid==2) and at+14<=limit and data[at+1]==12:
            if row is None:raise ValueError('Cellule XLSB hors plage')
            end=_RUN(data,at).end()
            for typ,c,n in _UNPACK(data[at:end]):
                if c>=width:raise ValueError('Cellule XLSB hors plage')
                if typ==7:
                    row[c+1]=st[n] if st is not None else n
                else:
                    if n&2:
                        if n>=0x80000000:n-=0x100000000
                        v=float(n>>2)
                    else:v=D(b'\0\0\0\0'+P(n&0xfffffffc))[0]
                    if n&1:v/=100
                    row[c+1]=v
            at=end
            continue
        at+=1;a=rid;shift=8
        while a&128 and shift<32:
            if at>=limit:raise ValueError('Identifiant XLSB incomplet')
            a=data[at];at+=1;rid|=a<<shift;shift+=8
        size=0;shift=0
        while True:
            if at>=limit:raise ValueError('Longueur XLSB incomplète')
            a=data[at];at+=1;size|=(a&127)<<shift;shift+=7
            if not a&128 or shift>=28:break
        if at+size>limit:
            data=data[at:]+read(max(_BLOCK,at+size-limit));limit=len(data);at=0
            if size>limit:raise ValueError('Enregistrement XLSB incomplet')
        body=data[at:at+size];at+=size
        if rid==b.ROW:
            r=U(body)[0]
            if r!=rn:
                if row is not None:yield rn+1,row
                rn=r;row={}
        elif rid==b.SHEETDATA_END:
            if row is not None:yield rn+1,row
            return
        elif b.BLANK<=rid<=b.FORMULA_BOOLERR and rid!=6:
            col=U(body)[0]+1
            if row is None or not 1<=col<=width:raise ValueError('Cellule XLSB hors plage')
            if rid==b.BLANK:v=None
            elif rid==b.NUM:
                n=I(body,8)[0];v=float(n>>2) if n&2 else D(b'\0\0\0\0'+P(n&0xfffffffc))[0]
                if n&1:v/=100
            elif rid in (b.BOOLERR,b.FORMULA_BOOLERR):v=hex(body[8])
            elif rid in (b.BOOL,b.FORMULA_BOOL):v=body[8]!=0
            elif rid in (b.FLOAT,b.FORMULA_FLOAT):v=D(body,8)[0]
            elif rid==b.STRING:
                v=U(body,8)[0]
                if st is not None:v=st[v]
            elif rid==b.FORMULA_STRING:
                length=U(body,8)[0];raw=body[12:12+length*2];v=raw.decode('utf-16',errors='replace') if len(raw)==length*2 else None
            else:continue
            if v is not None:row[col]=v
            else:row.pop(col,None)
