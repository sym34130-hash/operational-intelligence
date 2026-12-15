"""Purely fictitious VBA source fixture. No production grouping rows or macros."""
import json, struct, zipfile

ROWS=[['FICTIF-ID','FR00/000/VILLE FICTIVE','NOM FICTIF','BASE FICTIVE']]
REFERENCE=json.dumps(ROWS,ensure_ascii=False,indent=2).encode()
FREE=0xffffffff; END=0xfffffffe; FAT=0xfffffffd

def project(rows=ROWS):
    source=['Attribute VB_Name = "LIV_Lot1"','Private Sub R3DGroup()','Select Case id']
    for id,geo,name,group in rows:
        q=lambda s:'"'+s.replace('"','""')+'"'
        source.extend(['Case '+q(id),'If geo = '+q(geo)+' And nm = ('+q(name)+') Then groupName = '+q(group)])
    source.extend(['End Select','End Sub',''])
    body='\r\n'.join(source).encode('cp1252')
    assert len(body)<=4096
    stream=b'\x01'+struct.pack('<H',0x3fff)+body.ljust(4096,b' ')
    n=(len(stream)+511)//512
    header=bytearray(512);header[:8]=bytes.fromhex('d0cf11e0a1b11ae1')
    for off,value in [(24,0x3e),(26,3),(28,0xfffe),(30,9),(32,6)]:struct.pack_into('<H',header,off,value)
    for off,value in [(44,1),(48,1),(56,4096),(60,END),(64,0),(68,END),(72,0)]:struct.pack_into('<I',header,off,value)
    struct.pack_into('<109I',header,76,0,*([FREE]*108))
    fat=[FAT,END]+list(range(3,2+n))+[END];fat += [FREE]*(128-len(fat))
    directory=bytearray(512)
    def entry(i,name,kind,start,size,child=FREE):
        off=i*128;s=(name+'\0').encode('utf-16le');directory[off:off+len(s)]=s
        struct.pack_into('<HBBIII',directory,off+64,len(s),kind,1,FREE,FREE,child)
        struct.pack_into('<IQ',directory,off+116,start,size)
    entry(0,'Root Entry',5,END,0,1);entry(1,'LIV_Lot1',2,2,len(stream))
    return bytes(header)+struct.pack('<128I',*fat)+bytes(directory)+stream.ljust(n*512,b'\0')

def attach(path, rows=ROWS):
    with zipfile.ZipFile(path,'a',zipfile.ZIP_DEFLATED) as z:z.writestr('xl/vbaProject.bin',project(rows))
