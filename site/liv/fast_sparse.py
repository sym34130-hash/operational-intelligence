"""Streaming BIFF12 values, equivalent to bundled pyxlsb Worksheet.rows(sparse=True).
Only used for native pyxlsb worksheets, no workbook writes. Preserve all decoded cells.
"""
import struct
from pyxlsb import biff12 as b
from pyxlsb.worksheet import Worksheet
U=struct.Struct('<I').unpack_from
I=struct.Struct('<i').unpack_from
D=struct.Struct('<d').unpack_from
P=struct.Struct('<I').pack

def values(sh):
    fp=sh._reader._fp
    fp.seek(sh._data_offset)
    read=fp.read; st=sh._stringtable; width=sh.dimension.c+sh.dimension.w
    rn=-1; row=None
    while True:
        h=read(1)
        if not h: raise ValueError('Fin prématurée des données XLSB')
        rid=h[0]; a=rid; shift=8
        while a&128 and shift<32:
            h=read(1)
            if not h: raise ValueError('Identifiant XLSB incomplet')
            a=h[0];rid|=a<<shift;shift+=8
        size=0;shift=0
        while True:
            h=read(1)
            if not h: raise ValueError('Longueur XLSB incomplète')
            a=h[0];size|=(a&127)<<shift;shift+=7
            if not a&128 or shift>=28:break
        data=read(size)
        if len(data)!=size:raise ValueError('Enregistrement XLSB incomplet')
        if rid==b.ROW:
            r=U(data)[0]
            if r!=rn:
                if row is not None:yield rn+1,row
                rn=r;row={}
        elif rid==b.SHEETDATA_END:
            if row is not None:yield rn+1,row
            return
        elif b.BLANK<=rid<=b.FORMULA_BOOLERR and rid!=6:
            col=U(data)[0]+1
            if row is None or not 1<=col<=width:raise ValueError('Cellule XLSB hors plage')
            if rid==b.BLANK:v=None
            elif rid==b.NUM:
                n=I(data,8)[0];v=float(n>>2) if n&2 else D(b'\0\0\0\0'+P(n&0xfffffffc))[0]
                if n&1:v/=100
            elif rid in (b.BOOLERR,b.FORMULA_BOOLERR):v=hex(data[8])
            elif rid in (b.BOOL,b.FORMULA_BOOL):v=data[8]!=0
            elif rid in (b.FLOAT,b.FORMULA_FLOAT):v=D(data,8)[0]
            elif rid==b.STRING:
                v=U(data,8)[0]
                if st is not None:v=st[v]
            elif rid==b.FORMULA_STRING:
                length=U(data,8)[0];raw=data[12:12+length*2];v=raw.decode('utf-16',errors='replace') if len(raw)==length*2 else None
            else:continue
            if v is not None:row[col]=v
            else:row.pop(col,None)
