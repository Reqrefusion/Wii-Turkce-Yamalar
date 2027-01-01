"""Native Japanese-only coffee prompt; CP932 fullwidth ASCII Turkish fallback.
Append genuine donor glyphs, never alias CP932 or overwrite old glyphs.
"""
from pathlib import Path
import csv,hashlib,struct,re
import mesaj_arac as ma
import atlas_incele as atlas
import glif_yamala as gy
ROOT=Path(__file__).resolve().parents[1]
TAG=re.compile(r'\[\[([0-9A-F]{4})\]\]')
DONOR=(668,1,1);DONOR_TEX=(668,1,0)
KEYS={(183,0),(668,1,2)}|{(i,0,2) for i in range(671,678)}
def digest(b):return hashlib.sha256(b).hexdigest()
def table():return list(csv.DictReader((ROOT/'ceviri/coffee_cp932.csv').open(encoding='utf-8-sig',newline='')))
def key(s):return tuple(map(int,s.split('/')))
def native_map(b):
 n,w,h,cw,ch=struct.unpack_from('>5H',b,4);rows=[struct.unpack_from('>4H',b,16+i*8) for i in range(n)];assert [x[0] for x in rows]==list(range(n));return rows,(w,h,cw,ch)
def cp(ch):return int.from_bytes(ch.encode('cp932').ljust(2,b'\0'),'little')
def decode(row,ft):
 return ''.join(f'[[{v:04X}]]' if v>=0x8000 else ft[v][1].to_bytes(2,'little').rstrip(b'\0').decode('cp932') for v in row)
def line_widths(row,ft):
 widths=[];w=0
 for v in row:
  if v>=0x8000:widths.append(w);w=0
  else:w+=ft[v][2]
 return widths

def encode(s,rows):
 idx={}
 for v,c,w,f in rows:idx.setdefault(c,v)
 out=[];pos=0
 for mt in TAG.finditer(s):
  out.extend(idx[cp(c)] for c in s[pos:mt.start()]);out.append(int(mt.group(1),16));pos=mt.end()
 out.extend(idx[cp(c)] for c in s[pos:]);return tuple(out)

def cell_nibbles(buf,pages,geo,gid):
 w,h,cw,ch=geo;cols=w//cw;per=cols*(h//ch);p,slot=divmod(gid,per);t=pages[p];assert t[4]==8
 ox=slot%cols*cw;oy=slot//cols*ch;assert oy+ch<=t[3]
 for yy in range(oy,oy+ch):
  for xx in range(ox,ox+cw):
   off=t[5]+((yy//8)*(w//8)+xx//8)*32+(yy%8)*4+(xx%8)//2
   yield off,xx%2

def add_donor(font,tex,donor,dtex,needed):
 rows,geo=native_map(font);dr,dgeo=native_map(donor);assert geo==dgeo==(240,240,24,24)
 mapped={c for _,c,_,_ in rows};missing=sorted(set(needed)-mapped);dmap={}
 for x in dr:dmap.setdefault(x[1],x)
 assert all(c in dmap for c in missing)
 if not missing:return font,tex,0
 w,h,cw,ch=geo;expanded=gy.ensure_capacity(tex,w,h,cw,ch,len(rows)+len(missing));out=bytearray(expanded);pages=list(atlas.tpl(expanded));dp=list(atlas.tpl(dtex))
 assert all(t[4]==8 and t[8]==2 and t[7]==dp[0][7] for t in pages+dp)
 new=[]
 for c in missing:
  donor_gid,_,width,flags=dmap[c];gid=len(rows)+len(new);src=list(cell_nibbles(dtex,dp,geo,donor_gid));dst=list(cell_nibbles(out,pages,geo,gid));assert len(src)==len(dst)==cw*ch
  assert all(((out[o]&15) if lo else out[o]>>4)==0 for o,lo in dst)
  values=[]
  for (s,sl),(d,dl) in zip(src,dst):
   v=dtex[s]&15 if sl else dtex[s]>>4;values.append(v);out[d]=(out[d]&240)|v if dl else (out[d]&15)|(v<<4)
  assert any(values);new.append((gid,c,width,flags))
 f=bytearray(font[:16+8*len(rows)]);f+=b''.join(struct.pack('>4H',*x) for x in new);f+=font[16+8*len(rows):];struct.pack_into('>H',f,4,len(rows)+len(new));assert native_map(f)[0]==rows+new
 return bytes(f),bytes(out),len(new)

def coffee_changes(pack):
 alln,fonts,msgs,_=pack;rows=table();assert len(rows)==9 and {key(r['message']) for r in rows}==KEYS
 donor,dtex=alln[DONOR],alln[DONOR_TEX];out={};metrics={'text':0,'changed':0,'fonts':0,'glyphs':0}
 for r in rows:
  mk,fk,tk=map(key,(r['message'],r['font'],r['atlas']));assert int(r['archive'])==0
  expect_f=(183,2) if mk==(183,0) else mk[:-1]+(1,);expect_t=(183,1) if mk==(183,0) else mk[:-1]+(0,);assert (fk,tk)==(expect_f,expect_t)
  orig,font,tex=alln[mk],alln[fk],alln[tk];assert [digest(b) for b in (orig,font,tex,donor,dtex)]==[r[x] for x in ('message_sha256','font_sha256','atlas_sha256','donor_font_sha256','donor_atlas_sha256')]
  old=msgs[mk];oldrows,_=native_map(font);assert len(old)==1 and decode(old[0],oldrows)==r['JP'];tr=r['TR_CP932_ASCII'];assert TAG.findall(r['JP'])==TAG.findall(tr)
  required={cp(c) for c in TAG.sub('',tr)};newfont,newtex,glyphs=add_donor(font,tex,donor,dtex,required);newrows,_=native_map(newfont);seq=encode(tr,newrows);assert decode(seq,newrows)==tr and max(line_widths(seq,newrows))<=max(line_widths(old[0],oldrows))
  payload=struct.pack('>II',1,8)+struct.pack('>'+str(len(seq))+'H',*seq);assert ma.msg(payload)==[seq];out[mk]=payload
  if glyphs:assert fk!=DONOR and tk!=DONOR_TEX;out[fk]=newfont;out[tk]=newtex;metrics['fonts']+=1;metrics['glyphs']+=glyphs
  metrics['text']+=1;metrics['changed']+=int(payload!=orig)
 assert metrics['text']==metrics['changed']==9
 return out,metrics
