"""RTAE41 source-native marker and font regression proof; checker only.
Pipe is loader LF syntax. Four angle/bracket bytes are unchanged source-native
omissions: not evidence of supported visual glyphs, not newly added glyphs.
"""
from pathlib import Path
import hashlib,json,struct,csv
ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=Path(__file__).with_name('font_marker_evidence.json')
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RTAE41/kaynak/DATA/files/data'
DOL=Path.home()/'AppData/Local/Temp/opencode/wii/RTAE41/font_parser_source/sys/main.dol'
DOL_SHA='d2e874b4e6e7481b1b1871bb95694845d7cd3cb4ea7b44027fd16e67b90cd386'
MARKERS='<>[]|'
CODES={ord(c) for c in MARKERS}
FONT_NAMES=('Digital_Hawx_18_italic_bold','Digital_Hawx_50_Bold','Tango_Charlie_360','Tango_Charlie_Menu48px')
TANGO=('tango_charlie_360','tango_charlie_menu48px')
TR_CODES={0x81,0x8d,0x8f,0x90,0x9d,0x9e}
PROOF=(
 (0x800d233c,0xce37c,'3ac0000a','li r22,10'),
 (0x800d23ac,0xce3ec,'880300002c00007c408200089ac3000038630001880300007c0007754082ffe4','byte loop: compare 0x7c, replace with r22, advance until NUL'),
 (0x800d23d8,0xce418,'4bf45e39','store processed value'),
 (0x80493af7,0x48fbf7,'6d656e756d616e61676572732e63707000','menumanagers.cpp'),
 (0x80493b08,0x48fc08,'696400','id'),
 (0x80493b0b,0x48fc0b,'76616c756500','value'),
)
def sha(b):return hashlib.sha256(b).hexdigest()
def u(b,o):return struct.unpack_from('>I',b,o)[0]
def gs(b,o):
    assert 0<=o<len(b)
    return b[o:b.index(0,o)]
def marker_positions(t):return [[i,c]for i,c in enumerate(t)if c in MARKERS]
def source_records(b):
    n=u(b,4);base=u(b,28);assert base==28+4*n
    rr=[]
    for i in range(n):
        pos=base+44*i;assert u(b,28+4*i)==pos
        v=struct.unpack_from('>11I',b,pos)
        rr.append((v,gs(b,v[8]).decode('ascii'),gs(b,v[10])))
    return rr
def source_off_rows(b):
    n=struct.unpack_from('<I',b)[0];assert len(b)==12+n*17
    return [(b[12+17*i],struct.unpack_from('<4I',b,13+17*i))for i in range(n)]
def source_off(b):
    return dict(source_off_rows(b))
def tinfo_native(b):
    h,w=struct.unpack_from('>HH',b,0x14);fmt,off=struct.unpack_from('>II',b,0x18)
    return w,h,fmt,off
def cell_offsets(b,rect):
    h,w=struct.unpack_from('>HH',b,0x14);fmt,off=struct.unpack_from('>II',b,0x18)
    x,y,gw,gh=rect;assert x+gw<=w and y+gh<=h and gw>0 and gh>0
    result=[]
    for yy in range(y,y+gh):
        for xx in range(x,x+gw):
            if fmt==2:
                z=((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8
                result.append(off+z)
            elif fmt==5:
                z=((yy//4)*(w//4)+xx//4)*32+((yy%4)*4+xx%4)*2
                result.extend((off+z,off+z+1))
            else:raise AssertionError('native TPL format')
    assert all(k<len(b) for k in result)
    return result
def cell_hash(b,rect):return sha(bytes(b[k]for k in cell_offsets(b,rect)))
def overlaps(a,b):
    x,y,w,h=a;X,Y,W,H=b
    return x<X+W and X<x+w and y<Y+H and Y<y+h
def read_evidence():
    q=json.loads(EVIDENCE.read_text(encoding='utf-8'))
    assert q['dol_sha256']==DOL_SHA and q['dol_proof']==[list(x)for x in PROOF]
    return q
def dol_proof(path=DOL):
    if not path.exists():return False
    b=path.read_bytes();assert sha(b)==DOL_SHA,'native menu DOL hash mismatch'
    for va,o,h,s in PROOF:assert b[o:o+len(bytes.fromhex(h))]==bytes.fromhex(h),'native menu DOL proof mismatch'
    return True
def marker_records(rows,src):
    native=source_records(src);assert len(rows)==len(native)
    marked={}
    for j,(r,(v,k,raw))in enumerate(zip(rows,native)):
        assert str(j)==r['Sira'] and k==r['ID'] and raw.decode('cp1252')==r['EN'],'native EN source identity'
        en=marker_positions(r['EN']);tr=marker_positions(r['TR'])
        assert [c for i,c in en]==[c for i,c in tr],f'new/removed/reordered native marker ID {k}'
        if en:
            if any(c in '<>[]' for i,c in en):assert r['TR']==r['EN'],f'unverified literal marker changed ID {k}'
            marked[k]={'index':j,'EN':en,'TR':tr}
    return marked
def verify_markers(rows,src,kay=SOURCE,dol=DOL,report=True):
    e=read_evidence()
    assert marker_records(rows,src)==e['records'],'new/moved source marker pattern'
    for name in FONT_NAMES:
        b=(kay/'textures/fonts'/(name+'.off')).read_bytes()
        assert sha(b)==e['original_off_sha256'][name],'native OFF source identity'
        assert not CODES&set(source_off(b)), 'source marker map changed'
    checked=dol_proof(dol)
    if report:
        print('SOURCE MARKERS: pipe 0x7c -> LF proven in menu loader; DOL', 're-read exact' if checked else 'stored exact source proof (DOL not re-read)')
        print('SOURCE DISPLAY UNVERIFIED: < > [ ] absent in all four original OFF maps; same four complete source records, exactly preserved; no visual glyph claim.')
    return CODES
def missing_visual_bytes(rows,encoder,code_map,marker_exemptions):
    return sorted({b for r in rows for b in encoder(r['TR'])}-set(code_map)-{0x0A,0x20}-marker_exemptions)
def verify_ccd_source(rows,src,dst):
    a=source_records(src);b=source_records(dst);assert len(a)==len(b)==len(rows)
    aliases={}
    for j,((u,k,en),(v,K,tr),r)in enumerate(zip(a,b,rows)):
        assert k==K==r['ID'] and u[1:7]==v[1:7] and en.decode('cp1252')==r['EN'],'native CCD identity/metadata regression'
        assert all(gs(src,u[x])==gs(dst,v[x])for x in (0,7,8,9)),'native CCD source name regression'
        aliases.setdefault(u[10],set()).add(v[10])
    assert all(len(p)==1 for p in aliases.values()),'native CCD shared source pointer alias regression'
def verify_native_font(name,sb,db,so,do,images=None):
    e=read_evidence();old_rows=source_off_rows(so);new_rows=source_off_rows(do)
    ms=dict(old_rows);md=dict(new_rows)
    assert new_rows[:len(old_rows)]==old_rows,'native old records/duplicate code aliases/metrics regression'
    extra=new_rows[len(old_rows):];assert len(extra)==6 and {k for k,r in extra}==TR_CODES and not set(ms)&TR_CODES,'native glyph map coverage regression'
    assert set(md)==set(ms)|TR_CODES,'native glyph map key regression'
    assert len({r for k,r in new_rows})==len(new_rows),'native glyph rectangle alias regression'
    for c in TR_CODES:
        assert not any(overlaps(md[c],r)for k,r in new_rows if k!=c),'native new glyph overlap'
    oldoff=u(sb,0x1c);newoff=u(db,0x1c);allowed={p-oldoff for p in cell_offsets(sb,ms[ord('i')])}
    a=sb[oldoff:];b=db[newoff:newoff+len(a)];assert len(a)==len(b)
    diff={i for i,(x,y)in enumerate(zip(a,b))if x!=y}
    assert diff and diff<=allowed,'native old atlas byte regression outside documented i cell'
    # Editable native PNG masks retain original baseline proof; actual generated
    # cells are checked independently through this verifier's raw tile addresses.
    from font_assets import cell_expectations
    plan,source_rows,expected=cell_expectations(name,so,sb,images)
    expect=e['patched_cell_sha256'][name]
    assert source_rows==old_rows and list(tinfo_native(db))==plan['output_geometry']
    masked=bytearray(db)
    for c in TR_CODES|{ord('i')}:
        rect,raw,baseline=expected[c]
        assert rect==md[c] and baseline==expect[f'{c:02x}'],'editable mask baseline geometry/identity changed'
        positions=cell_offsets(db,rect)
        assert bytes(db[k]for k in positions)==raw,'native added/modified glyph differs from indexed mask'
        for k in positions:masked[k]=0
    assert sha(masked)==plan['noneditable_tpl_sha256'],'native bytes outside editable cells differed'
def bootstrap():
    assert not EVIDENCE.exists() and dol_proof()
    r=list(csv.DictReader((ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='')))
    src=(SOURCE/'ini/english.ccd').read_bytes()
    marked=marker_records(r,src);assert len(marked)==14
    e={'dol_sha256':DOL_SHA,'dol_proof':[list(x)for x in PROOF],'records':marked,'original_off_sha256':{},'patched_cell_sha256':{}}
    for name in FONT_NAMES:
        b=(SOURCE/'textures/fonts'/(name+'.off')).read_bytes();assert not CODES&set(source_off(b));e['original_off_sha256'][name]=sha(b)
    for name in TANGO:
        p=ROOT/'yama/riivolution/RTAE41/files/data/textures/fonts';b=(p/(name+'.tpl')).read_bytes();m=source_off((p/(name+'.off')).read_bytes())
        e['patched_cell_sha256'][name]={f'{c:02x}':cell_hash(b,m[c]) for c in sorted(TR_CODES|{ord('i')})}
    EVIDENCE.write_text(json.dumps(e,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    import sys
    assert sys.argv[1:]==['--bootstrap'];bootstrap()

