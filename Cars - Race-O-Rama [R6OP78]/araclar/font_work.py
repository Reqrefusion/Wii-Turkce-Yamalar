"""Editable exact CI8 donor-cell indices with native CEL metric records."""
from pathlib import Path
from PIL import Image
import hashlib,json,struct,sys,numpy as np
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar'/'font_cells'
def sha(b):return hashlib.sha256(b).hexdigest()
def info():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
DONORS={191:0x011F,193:0x011E,204:0x0131,161:0x0130,223:0x015F,245:0x015E}
def key(g,c):return sha(g)+'|'+sha(c)
def parts():
    import yama_uret as y
    a=y.U8(y.KAYNAK_ARC.read_bytes());b=y.U8((y.RI_KLASOR/'files/E.arc').read_bytes())
    for name in ['18_BodegaSans-Medium','FE_GarageGothicBlack']:
        for suffix in (['','_3D','_popup','_trc'] if name.startswith('18_') else ['','_3D']):
            cn=name+suffix+'.cel';gn=name+'.gct'
            i=next(i for i,n in enumerate(a.nodes) if n[0]==0 and n[1]==cn);j=next(i for i,n in enumerate(a.nodes) if n[0]==0 and n[1]==gn)
            assert b.nodes[i][1]==cn and b.nodes[j][1]==gn
            yield cn,gn,a.veriler[j],a.veriler[i],b.veriler[j],b.veriler[i]
def capture():
    import yama_uret as y
    BASE.mkdir(parents=True,exist_ok=True)
    plan={}
    for cn,gn,g,c,tg,tc in parts():
        assert y.font_yamala(g,c)==(tg,tc)
        k=key(g,c)
        if k in plan:
            assert plan[k]['target_gct']==sha(tg) and plan[k]['target_cel']==sha(tc)
            plan[k]['members'].append([cn,gn]);continue
        a,*_=y.gct_ci8_coz(g);b,*_=y.gct_ci8_coz(tg)
        ar={r[1]:r for r in y.cel_coz(c)[0]};br={r[1]:r for r in y.cel_coz(tc)[0]}
        palette=g[0x0c:0x20c];rgb=[rgb for i in range(256) for rgb in y.sed_coz(int.from_bytes(palette[i*2:i*2+2],'big'))]
        rows=[]
        for old,new in DONORS.items():
            pos,_,fl,f=ar[old];x0,y0,x1,y1=[round(v*256) for v in fl]
            q=br[new];assert q[0]==pos and q[2]==fl
            cell=b[y0:y1,x0:x1].copy();fn=f'g{len(plan)}_{new:04x}.png'
            im=Image.fromarray(cell,'P');im.putpalette(rgb);im.save(BASE/fn)
            rows.append({'old':old,'new':new,'pos':pos,'uv':list(fl),'box':[x0,y0,x1,y1],'source_pixel_sha256':sha(a[y0:y1,x0:x1].tobytes()),'target_pixel_sha256':sha(cell.tobytes()),'source_metrics':list(f),'target_metrics':list(q[3]),'file':fn})
        plan[k]={'source_gct':sha(g),'source_cel':sha(c),'target_gct':sha(tg),'target_cel':sha(tc),'palette_native_hex':palette.hex(),'rgb_palette':rgb,'members':[[cn,gn]],'glyphs':rows}
    assert sum(len(x['members']) for x in plan.values())==6
    (BASE/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('R6OP78',len(plan),'unique native GCT/CEL pairs',len(plan)*6,'editable CI8 cells')
def mask(p,row):
    with Image.open(BASE/row['file']) as im:
        x0,y0,x1,y1=row['box'];assert im.mode=='P' and im.size==(x1-x0,y1-y0) and im.getpalette()==p['rgb_palette']
        return np.array(im)
def apply(g,c):
    import yama_uret as y
    p=info()[key(g,c)];assert g[0x0c:0x20c].hex()==p['palette_native_hex']
    a,*_=y.gct_ci8_coz(g);out=bytearray(c);r={r[1]:r for r in y.cel_coz(c)[0]}
    for row in p['glyphs']:
        pos,_,fl,f=r[row['old']];assert pos==row['pos'] and list(fl)==row['uv'] and list(f)==row['source_metrics']
        x0,y0,x1,y1=row['box'];assert sha(a[y0:y1,x0:x1].tobytes())==row['source_pixel_sha256']
        a[y0:y1,x0:x1]=mask(p,row)
        struct.pack_into('<H',out,pos,row['new']);struct.pack_into('<5H',out,pos+24,*row['target_metrics'])
    return y.gct_ci8_yaz(g,a),bytes(out)
def validate(g,c,tg,tc):
    import yama_uret as y
    p=info()[key(g,c)];assert g[:0x224]==tg[:0x224]
    a,*_=y.gct_ci8_coz(tg);r={r[1]:r for r in y.cel_coz(tc)[0]}
    for row in p['glyphs']:
        pos,_,fl,f=r[row['new']];assert pos==row['pos'] and list(fl)==row['uv'] and list(f)==row['target_metrics']
        x0,y0,x1,y1=row['box'];assert np.array_equal(a[y0:y1,x0:x1],mask(p,row))
def verify():
    for cn,gn,g,c,tg,tc in parts():
        assert apply(g,c)==(tg,tc);validate(g,c,tg,tc)
    print('R6OP78 2 GCT + 6 CEL byte exact HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
