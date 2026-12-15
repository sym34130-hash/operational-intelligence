"""Read the validated grouping table from the workbook's VBA source, never execute VBA.
No customer mapping is distributed with this code. The caller verifies the exact digest.
"""
import json, re, struct, zipfile

MAX_VBA = 16 * 1024 * 1024
MAX_SOURCE = 2 * 1024 * 1024
END = 0xfffffffe
FREE = 0xffffffff
U = lambda b, o: struct.unpack_from('<I', b, o)[0]
H = lambda b, o: struct.unpack_from('<H', b, o)[0]

def _check(ok):
    if not ok:
        raise ValueError('Structure du référentiel VBA Liv invalide')

def _module(blob):
    _check(len(blob) >= 512 and blob[:8] == bytes.fromhex('d0cf11e0a1b11ae1'))
    major, shift, mini_shift = H(blob,26), H(blob,30), H(blob,32)
    _check((major, shift) in ((3,9),(4,12)) and mini_shift == 6 and H(blob,28)==0xfffe)
    ss, ms = 1<<shift, 1<<mini_shift
    _check(len(blob)%ss==0 and U(blob,56)==4096)
    nsec = len(blob)//ss-1
    def sec(n):
        _check(0<=n<nsec)
        return blob[(n+1)*ss:(n+2)*ss]
    def ints(b): return struct.unpack('<%dI'%(len(b)//4),b)
    dif = [x for x in ints(blob[76:512]) if x!=FREE]
    n=U(blob,68); seen=set(); nd=U(blob,72)
    _check(nd<=nsec)
    for _ in range(nd):
        _check(n not in seen); seen.add(n); v=ints(sec(n)); dif.extend(x for x in v[:-1] if x!=FREE); n=v[-1]
    _check(len(dif)==U(blob,44) and len(dif)<=nsec and len(set(dif))==len(dif))
    fat=[]
    for i in dif: fat.extend(ints(sec(i)))
    def chain(n, tab, read, limit):
        out=[]; seen=set(); size=0
        while n!=END:
            _check(0<=n<len(tab) and n not in seen)
            seen.add(n); part=read(n); size+=len(part); _check(size<=limit)
            out.append(part); n=tab[n]
        return b''.join(out)
    directory=chain(U(blob,48),fat,sec,MAX_VBA)
    entries=[]
    for i in range(0,len(directory),128):
        d=directory[i:i+128]; ln=H(d,64); kind=d[66]
        if not kind: continue
        _check(2<=ln<=64 and ln%2==0)
        size=struct.unpack_from('<Q',d,120)[0]
        if major==3: size &= 0xffffffff
        entries.append((d[:ln-2].decode('utf-16le'),kind,U(d,116),size))
    roots=[x for x in entries if x[1]==5]
    modules=[x for x in entries if x[0].casefold()=='liv_lot1' and x[1]==2]
    _check(len(roots)==len(modules)==1)
    _,_,start,size=modules[0]; _check(0<size<=MAX_VBA)
    if size>=4096:
        stream=chain(start,fat,sec,MAX_VBA)
    else:
        root=roots[0]; mini=chain(root[2],fat,sec,MAX_VBA)[:root[3]]
        mf=ints(chain(U(blob,60),fat,sec,MAX_VBA))
        def mini_sec(n):
            _check(0<=n<len(mini)//ms); return mini[n*ms:(n+1)*ms]
        stream=chain(start,mf,mini_sec,4096)
    _check(len(stream)>=size)
    return stream[:size]

def _decompress(d, first_only=False):
    _check(d and d[0]==1); o=1; out=bytearray()
    while o<len(d):
        _check(o+2<=len(d)); h=H(d,o); sz=(h&0xfff)+3
        _check(h&0x7000==0x3000 and o+sz<=len(d)); end=o+sz; o+=2; chunk=bytearray()
        if not h&0x8000:
            _check(end-o==4096); chunk.extend(d[o:end]); o=end
        else:
            while o<end:
                flags=d[o]; o+=1
                for bit in range(8):
                    if o>=end: break
                    if flags&(1<<bit):
                        _check(o+2<=end); t=H(d,o); o+=2
                        bits=max(4,(len(chunk)-1).bit_length()); mask=0xffff>>bits
                        off=(t>>(16-bits))+1; length=(t&mask)+3
                        _check(off<=len(chunk) and len(chunk)+length<=4096)
                        for _ in range(length): chunk.append(chunk[-off])
                    else: chunk.append(d[o]); o+=1
                _check(len(chunk)<=4096)
        out.extend(chunk); _check(len(out)<=MAX_SOURCE)
        if first_only: break
    return bytes(out)

def _source(d):
    # Only the named module, only a valid compressed source starting with its exact attribute.
    prefix=b'Attribute VB_Name = "LIV_Lot1"'
    pos=0; tries=0
    while True:
        off=d.find(b'\x01',pos); pos=off+1
        if off<0 or off+3>len(d): break
        if H(d,off+1)&0x7000!=0x3000: continue
        tries+=1; _check(tries<=100000)
        try: first=_decompress(d[off:],True)
        except (ValueError,IndexError,struct.error): continue
        if first.startswith(prefix): return _decompress(d[off:]).decode('cp1252')
    raise ValueError('Module VBA Liv introuvable')

_LITERAL=r'"(?:[^"\r\n]|"")*"'
_TOKEN=re.compile(_LITERAL+r'|ChrW\(\d{1,5}\)',re.I)
def _text(expr):
    pos=0; out=[]
    for m in _TOKEN.finditer(expr):
        _check(expr[pos:m.start()].strip()==('' if not out else '&'))
        t=m.group(); out.append(t[1:-1].replace('""','"') if t.startswith('"') else chr(int(t[5:-1])))
        pos=m.end()
    _check(bool(out) and not expr[pos:].strip())
    return ''.join(out)

def parse_source(src):
    funcs=re.findall(r'^Private Sub R3DGroup\b[^\n]*\n(.*?)^End Sub\s*$',src.replace('\r\n','\n'),re.M|re.S|re.I)
    _check(len(funcs)==1)
    blocks=re.findall(r'^\s*Select Case id\s*\n(.*?)^\s*End Select\s*$',funcs[0],re.M|re.S|re.I)
    _check(len(blocks)==1)
    lines=[x.strip() for x in blocks[0].splitlines() if x.strip()]
    _check(0<len(lines)<=10000 and len(lines)%2==0)
    rows=[]
    for i in range(0,len(lines),2):
        a=re.fullmatch(r'Case ('+_LITERAL+r')',lines[i],re.I)
        b=re.fullmatch(r'If geo = ('+_LITERAL+r') And nm = \((.+)\) Then groupName = ('+_LITERAL+r')',lines[i+1],re.I)
        _check(a is not None and b is not None)
        rows.append([_text(a[1]),_text(b[1]),_text(b[2]),_text(b[3])])
    _check(len({tuple(r[:3]) for r in rows})==len(rows))
    return json.dumps(rows,ensure_ascii=False,indent=2).encode('utf-8')

def extract_reference(path):
    try:
        with zipfile.ZipFile(path) as z:
            info=z.getinfo('xl/vbaProject.bin'); _check(0<info.file_size<=MAX_VBA)
            return parse_source(_source(_module(z.read(info))))
    except (KeyError,ValueError,UnicodeError,IndexError,struct.error,zipfile.BadZipFile) as e:
        raise ValueError('Référentiel Liv intégré non lisible. Choisir le classeur LIV actualisé et enregistré avec ses macros.') from e
