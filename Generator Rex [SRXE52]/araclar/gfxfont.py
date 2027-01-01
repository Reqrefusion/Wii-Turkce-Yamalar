# Scaleform GFX DefineFont3 outlines: append native Turkish glyphs without reindexing old glyphs.
import struct,collections,math
from format import asset
TR='ÇĞİÖŞÜçğıöşü'
def tags(raw):
    assert raw[:3]==b'GFX' and struct.unpack_from('<I',raw,4)[0]==len(raw)
    i=8+(5+4*(raw[8]>>3)+7)//8+4
    while i<len(raw):
        start=i;h=struct.unpack_from('<H',raw,i)[0];i+=2;tag=h>>6;n=h&63
        if n==63:n=struct.unpack_from('<I',raw,i)[0];i+=4
        assert i+n<=len(raw)
        yield tag,start,i,raw[i:i+n]
        i+=n
        if tag==0:break
    assert i==len(raw)
def font(b):
    fid,flags,lang,nm=struct.unpack_from('<HBBB',b);name=b[5:5+nm];n=struct.unpack_from('<H',b,5+nm)[0];start=7+nm
    w=4 if flags&8 else 2;cw=2 if flags&4 else 1
    offs=[start+int.from_bytes(b[start+w*i:start+w*(i+1)],'little') for i in range(n+1)]
    assert offs[0]>=start+(n+1)*w and offs==sorted(offs)
    ct=offs[-1];codes=[int.from_bytes(b[ct+cw*i:ct+cw*(i+1)],'little') for i in range(n)]
    assert len(set(codes))==n and ct+n*cw<=len(b)
    shapes=[b[offs[i]:offs[i+1]] for i in range(n)];pos=ct+n*cw
    if flags&128:
        metrics=b[pos:pos+6];pos+=6
        adv=list(struct.unpack_from('<'+'h'*n,b,pos));pos+=2*n
        bounds=[]
        for i in range(n):
            bits=b[pos]>>3;ln=(5+4*bits+7)//8;bounds.append(b[pos:pos+ln]);pos+=ln
        kern=b[pos:];kn=struct.unpack_from('<H',kern)[0];assert len(kern)==2+kn*(2*cw+2)
    else:
        assert pos==len(b);metrics=b'';adv=[0]*n;bounds=[b'']*n;kern=b''
    return (fid,flags,lang,name,dict(zip(codes,zip(shapes,adv,bounds))),metrics,kern)
class Reader:
    def __init__(self,b):self.b=b;self.p=0
    def read(self,n,signed=False):
        q=0
        for i in range(n):q=q*2+((self.b[self.p//8]>>(7-self.p%8))&1);self.p+=1
        return q-(1<<n) if signed and n and q>>(n-1) else q
class Writer:
    def __init__(self):self.b=bytearray();self.p=0
    def write(self,v,n):
        v&=(1<<n)-1
        for i in range(n-1,-1,-1):
            if self.p%8==0:self.b.append(0)
            self.b[-1]|=((v>>i)&1)<<(7-self.p%8);self.p+=1
    def signed(self,v,n):self.write(v,n)
def bits(v):
    return max(2,abs(v).bit_length()+1)
def shape(raw):
    r=Reader(raw);f,l=r.read(4),r.read(4);assert (f,l)==(1,0)
    paths=[]
    while True:
        if not r.read(1):
            flag=r.read(5)
            if not flag:break
            assert flag in (1,3),(flag,raw[:10])
            n=r.read(5);start=(r.read(n,True),r.read(n,True));paths.append([start,[]])
            if flag&2:assert r.read(f)==1
        else:
            straight=r.read(1);n=r.read(4)+2
            if straight:
                if r.read(1):dx,dy=r.read(n,True),r.read(n,True)
                else:
                    if r.read(1):dx,dy=0,r.read(n,True)
                    else:dx,dy=r.read(n,True),0
                paths[-1][1].append(('l',dx,dy))
            else:paths[-1][1].append(('q',*(r.read(n,True) for _ in range(4))))
    return paths
def encode(paths):
    w=Writer();w.write(1,4);w.write(0,4)
    for i,((x,y),edges) in enumerate(paths):
        w.write(0,1);w.write(3 if not i else 1,5);n=max(bits(x),bits(y));assert n<=31
        w.write(n,5);w.signed(x,n);w.signed(y,n)
        if not i:w.write(1,1)
        for kind,*ds in edges:
            w.write(1,1);w.write(kind=='l',1);n=max(bits(v) for v in ds);assert n<=17
            w.write(n-2,4)
            if kind=='l':w.write(1,1)
            for v in ds:w.signed(v,n)
    w.write(0,6);return bytes(w.b)
def bbox(path):
    (x,y),edges=path;xx=[x];yy=[y]
    for kind,*ds in edges:
        for i in range(0,len(ds),2):x+=ds[i];y+=ds[i+1];xx.append(x);yy.append(y)
    return min(xx),min(yy),max(xx),max(yy)
def shift(path,dx,dy):
    (x,y),edges=path;return [(x+dx,y+dy),list(edges)]
def polygon(points):
    a=points[0];return [a,[('l',x-u,y-v) for (u,v),(x,y) in zip(points,points[1:]+[a])]]
def rect(x0,y0,x1,y1):return polygon([(x0,y0),(x0,y1),(x1,y1),(x1,y0)])
def mergebox(paths):
    r=[bbox(p) for p in paths];return min(x[0] for x in r),min(x[1] for x in r),max(x[2] for x in r),max(x[3] for x in r)
def synth(ch,available):
    # Prefer original family glyph outlines; for Turkish marks, re-use dot/cedilla
    # contours from the same font and retain the exact native base advance.
    bases={'Ç':'C','Ğ':'G','İ':'I','Ö':'O','Ş':'S','Ü':'U','ç':'c','ğ':'g','ı':'i','ö':'o','ş':'s','ü':'u','â':'a','î':'i','û':'u','Â':'A','Î':'I','Û':'U'}
    base=bases[ch];raw,adv,bd=available[ord(base)];paths=shape(raw)
    if ch=='ı':
        assert len(paths)>=2;paths=[max(paths,key=lambda p:bbox(p)[3]-bbox(p)[1])]
    else:
        x0,y0,x1,y1=mergebox(paths);cx=(x0+x1)//2;cap=y1-y0;th=max(600,cap//9)
        def accent_from(letter,condition):
            q=available.get(ord(letter))
            if not q:return None
            a=[p for p in shape(q[0]) if condition(bbox(p))]
            return a[-1] if a else None
        if ch in 'ÇçŞş':
            ac=accent_from('Ç' if ch.isupper() else 'ç',lambda q:q[1]>=0)
            if ac:
                a,b,c,e=bbox(ac);paths.append(shift(ac,cx-(a+c)//2,y1+max(200,th//3)-b))
            else:
                paths.append(polygon([(cx-th//2,y1+300),(cx+th//2,y1+300),(cx+th//2,y1+th),(cx+th,y1+2*th),(cx-th,y1+2*th),(cx-th,y1+th),(cx,y1+th)]))
        elif ch in 'ÖöÜüİ':
            donor='Ï' if ch.isupper() else 'ï';ac=accent_from(donor,lambda q:q[3]<y0-200)
            if ac:
                a,b,c,e=bbox(ac);w=c-a;h=e-b;dy=y0-th//2-e
                for x in ([cx] if ch=='İ' else [cx-th, cx+th]):paths.append(shift(ac,x-(a+c)//2,dy))
            else:
                h=th;w=th*2
                for x in ([cx] if ch=='İ' else [cx-th*2,cx+th*2]):paths.append(rect(x-w//2,y0-th*2,x+w//2,y0-th))
        elif ch in 'Ğğ':
            half=max(1800,(x1-x0)//4);top=y0-th*3;bottom=y0-th
            p=[(cx-half,top),[('q',half//2,2*th,half-half//2,0),('q',half//2,0,half-half//2,-2*th),('l',-th,0),('q',-(half-th)//2,th,-(half-th)+(half-th)//2,0),('q',-(half-th)//2,0,-(half-th)+(half-th)//2,-th),('l',-th,0)]]
            paths.append(p)
        else:
            half=max(1600,(x1-x0)//4)
            y=y0-th
            paths.append(polygon([(cx-half,y),(cx,y-th*2),(cx+half,y),(cx+half-th,y),(cx,y-th),(cx-half+th,y)]))
    out=encode(paths);assert shape(out)==paths
    return out,adv,bd
def fontpack(old,additions):
    fid,flags,lang,name,rr,metrics,kern=font(old);assert flags&128 and flags&4
    allg=dict(rr);allg.update(additions)
    width=4 if flags&8 else 2;n=len(allg);shapes=b''.join(x[0] for x in allg.values())
    if width==2 and (n+1)*2+len(shapes)>=65536:width=4;flags|=8
    p=(n+1)*width;offs=[]
    for sh,a,b in allg.values():offs.append(p);p+=len(sh)
    offs.append(p)
    head=struct.pack('<HBBB',fid,flags,lang,len(name))+name+struct.pack('<H',n)
    out=head+b''.join(x.to_bytes(width,'little') for x in offs)+shapes+struct.pack('<'+'H'*n,*allg)+metrics+struct.pack('<'+'h'*n,*(x[1] for x in allg.values()))+b''.join(x[2] for x in allg.values())+kern
    check=font(out);assert check[4]==allg and list(check[4])==list(allg)
    return out
class Fonts:
    def __init__(self,d,rows):
        self.families={};self.records={}
        for r in rows:
            if r[1]!='Flash_Resource':continue
            raw=asset(d,r)[0][1]
            for tag,st,at,b in tags(raw):
                if tag!=75:continue
                q=font(b);fid,flags,lang,name,rr,metrics,kern=q
                if flags&128 and flags&4:
                    fam=(name,flags&3);self.families.setdefault(fam,{})
                    for c,x in rr.items():self.families[fam].setdefault(c,x)
                self.records[r[0],fid]=q
    def patch(self,raw,needed,resource_name=None):
        out=bytearray();last=0;ng=0;changed=0
        for tag,start,at,b in tags(raw):
            if tag!=75:continue
            fid,flags,lang,name,rr,metrics,kern=font(b)
            if not flags&128 or not flags&4 or sum(65<=c<=90 or 97<=c<=122 for c in rr)<20:continue
            family=self.families[(name,flags&3)];available=dict(family)|rr
            # Add all Turkish letters in every text-capable font, and other Latin
            # letters needed by the actual translated strings when the family has them.
            miss=set(map(ord,TR))|{ord(c) for c in needed if c.isalpha() and ord(c)<0x250}
            miss|={ord(c) for c in needed if 32<=ord(c)<65535 and ord(c) in family}
            miss-=rr.keys();add={}
            for c in sorted(miss):
                if c in available:add[c]=available[c];continue
                if chr(c) in 'ÇĞİÖŞÜçğıöşüâîûÂÎÛ':add[c]=synth(chr(c),available);continue
                # Native font family may not include some unrelated alphabetic characters.
            if not add:continue
            from native_inputs import editable_gfx
            assert resource_name is not None,'native editable font requires source resource name'
            add=editable_gfx(resource_name,raw,b,(fid,flags,lang,name,rr,metrics,kern),add)
            new=fontpack(b,add);out+=raw[last:start];out+=struct.pack('<HI',(75<<6)|63,len(new))+new;last=at+len(b);ng+=len(add);changed+=1
        if not changed:return raw,0,0
        out+=raw[last:];struct.pack_into('<I',out,4,len(out));result=bytes(out)
        assert len(list(tags(result)))==len(list(tags(raw)))
        return result,ng,changed
