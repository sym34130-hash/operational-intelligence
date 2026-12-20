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

# Common BDD run: RK in C then 27 SST cells in D:AD. Every type, length
# and column is matched byte-for-byte before unpacking all indices together.
# Any deviation, short read or unknown layout falls back to the generic reader.
_SOURCE_BLOCK=re.compile(rb'\x02\x0c\x02\x00\x00\x00.{8}'+b''.join(
    rb'\x07\x0c'+re.escape(P(c))+rb'.{8}' for c in range(3,30)),re.DOTALL).match
_TEXT_IDS=struct.Struct('<'+'10xI'*27).unpack_from
# Exact encodings of three non-cell metadata records (37, 2176, 38).
_META=re.compile(rb'\x25\x06.{6}\x80\x08\x02.{2}\x26\x00',re.DOTALL).match

def values(sh,dense=0):
    fp=sh._reader._fp
    fp.seek(sh._data_offset)
    read=fp.read; st=sh._stringtable; width=sh.dimension.c+sh.dimension.w
    if type(st) is StringTable:st=st._strings
    rn=-1; row=None
    key=st.__getitem__ if st is not None else None
    # Declared dense width bounds allocation even in unusually wide workbooks.
    fast=bool(dense>=30 and width>=30 and key is not None)
    column_offset=0 if dense else 1
    data=b'';at=0;limit=0
    while True:
        # Keep the header (up to 8 bytes) and common short records together.
        if at+14>limit:
            data=data[at:]+read(_BLOCK);limit=len(data);at=0
            if not data:raise ValueError('Fin prématurée des données XLSB')
        rid=data[at]
        if rid==37:
            metadata=_META(data,at)
            if metadata:
                at=metadata.end()
                continue
        if (rid==7 or rid==2) and at+14<=limit and data[at+1]==12:
            if row is None:raise ValueError('Cellule XLSB hors plage')
            if rid==2 and fast:
                sequence=_SOURCE_BLOCK(data,at)
                if sequence:
                    n=I(data,at+10)[0]
                    v=float(n>>2) if n&2 else D(b'\0\0\0\0'+P(n&0xfffffffc))[0]
                    row[2]=v/100 if n&1 else v
                    row[3:30]=map(key,_TEXT_IDS(data,at+14))
                    at=sequence.end()
                    continue
            end=_RUN(data,at).end()
            for typ,c,n in _UNPACK(data[at:end]):
                if c>=width:raise ValueError('Cellule XLSB hors plage')
                if typ==7:
                    v=st[n] if st is not None else n
                else:
                    if n&2:
                        if n>=0x80000000:n-=0x100000000
                        v=float(n>>2)
                    else:v=D(b'\0\0\0\0'+P(n&0xfffffffc))[0]
                    if n&1:v/=100
                if not dense or c<dense:row[c+column_offset]=v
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
                rn=r;row=[None]*dense if dense else {}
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
            if dense:
                if col<=dense:row[col-1]=v
            elif v is not None:row[col]=v
            else:row.pop(col,None)
