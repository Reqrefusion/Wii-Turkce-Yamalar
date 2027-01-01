"""Reproduce small native editable-source references, without copying original CPK or media."""
import csv,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from metin_parcala import GAME,SOURCE
from london_codec import cpk,read,u8
from swtd_native import textures,ci8,pal
from surfride_ci8 import roi,render,quantize
sys.path.insert(0,str(GAME.parent/'araclar'))
import brfnt_tr as BT

def sha(v):return hashlib.sha256(v).hexdigest()
def main():
    out=GAME/'varliklar'/'surfride_kaynak';out.mkdir(parents=True,exist_ok=True)
    rows=list(csv.DictReader((GAME/'ceviri'/'surfride_ci8.csv').open(encoding='utf-8-sig',newline='')))
    info=[];arrays={};previews=[]
    with SOURCE.open('rb') as f:
        _,rr=cpk(f);idx={(x['DirName']+'/'+x['FileName']):x for x in rr};cache={}
        def member(key,name):
            if key not in idx:return None
            if key not in cache:
                d=read(f,idx[key]);cache[key]={n:d[o:o+l] for n,o,l,_ in u8(d) if n.endswith('.swtd')}
            return cache[key].get(name)
        for num,row in enumerate(rows):
            key,name,ti=row['archive'],row['member'],int(row['texture']);b=member(key,name);assert sha(b)==row['sha256']
            t=textures(b)[ti];_,w,h,fmt,o,n,pa=t;assert fmt==9
            ix=ci8(b,t);P=pal(b,pa);x,y,X,Y=roi(row);v=ix[y:Y,x:X].copy();q=quantize(render(row,X-x,Y-y),P);alpha=P[v][:,:,3];both=(alpha==0)&(P[q][:,:,3]==0);q[both]=v[both]
            rid=f'{num:03}';arrays[f'source_{rid}']=v;arrays[f'translated_{rid}']=q;arrays[f'palette_{rid}']=P
            ref=dict(row,asset_id=rid,texture_width=w,texture_height=h,texture_fmt=fmt,texture_sha256=sha(b[o:o+n]),palette_sha256=sha(b[pa:pa+512]))
            for lang in ('fr','ge','it','sp','du'):
                alt=key[:-7]+f'_{lang}.arc';data=member(alt,name);result={}
                if data is not None:
                    try:
                        a=textures(data)[ti];_,W,H,F,off,size,palp=a;result={'archive':alt,'member':name,'texture':ti,'width':W,'height':H,'fmt':F,'member_sha256':sha(data),'texture_sha256':sha(data[off:off+size]),'geometry_matches_en':(W,H,F)==(w,h,fmt)}
                    except (AssertionError,ValueError,IndexError):pass
                ref[lang.upper()+'_native_reference']=json.dumps(result,ensure_ascii=False,separators=(',',':')) if result else ''
            info.append(ref)
            previews.append((rid,row['EN'],row['TR'],Image.fromarray(P[v],'RGBA'),Image.fromarray(P[q],'RGBA')))
        fr=next(x for x in rr if x['DirName']=='Font' and x['FileName']=='font.brfnt');data=read(f,fr);font=BT.Font(data);font_arrays={};glyphs={}
        for ch in 'gGiIsSçÇöÖüÜğĞıİşŞ':
            if ord(ch) not in font.cmap:continue
            gid=font.cmap[ord(ch)];glyphs[f'U+{ord(ch):04X}']=gid;font_arrays[f'U{ord(ch):04X}']=np.asarray(font.matris(gid),dtype=np.uint8)
        np.savez_compressed(out/'font_donor_masks.npz',**font_arrays)
        (out/'font_source.json').write_text(json.dumps({'archive':'Font/font.brfnt','sha256':sha(data),'original_character_mappings':len(font.cmap),'donor_and_existing_Turkish_glyphs':glyphs},ensure_ascii=False,indent=2),encoding='utf8')
    with (GAME/'ceviri'/'surfride_kaynak.csv').open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(info[0]));wr.writeheader();wr.writerows(info)
    np.savez_compressed(out/'ci8_roi_palette.npz',**arrays)
    # Contact sheets are source and translation previews for manual review/editing.
    for page,start in enumerate(range(0,len(previews),33),1):
        group=previews[start:start+33];canvas=Image.new('RGB',(3*360,((len(group)+2)//3)*112),'#283542');draw=ImageDraw.Draw(canvas)
        for j,(rid,en,tr,a,b) in enumerate(group):
            x=(j%3)*360;y=(j//3)*112;draw.text((x+4,y+3),(rid+' '+en.replace('\n',' ')+' / '+tr.replace('\n',' '))[:59],fill='white')
            for dx,im in ((3,a),(182,b)):
                im.thumbnail((174,82));canvas.paste(im,(x+dx,y+22),im)
        canvas.save(out/f'etiket_onizleme_{page:02}.png',optimize=True)
    print(len(info),'native graph references;',len(arrays),'editable arrays;',len(glyphs),'font donor glyphs')
if __name__=='__main__':main()
