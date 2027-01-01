"""Read-only source-native page evidence verification. No output file or patch is written."""
from pathlib import Path
import argparse,struct,hashlib,json
import font_native as N
ROOT=Path(__file__).resolve().parents[1]
BASE=Path.home()/'AppData/Local/Temp/opencode/wii/SGHE41'
EVIDENCE=ROOT/'varliklar/fontlar/font_page_kaynak_kaniti.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def nlg_hash(s):
 h=-1
 for c in s.encode('ascii'):h=(h*33+c)&0xffffffff
 return h

def verify(dol,fonts):
 m=json.loads(EVIDENCE.read_text(encoding='utf8'));b=dol.read_bytes();assert sha(b)==m['dol_sha256'] and len(b)==m['dol_size'];h=struct.unpack_from('>54I',b);sections=[(h[i],h[18+i],h[36+i]) for i in range(18) if h[36+i]]
 for x in m['ranges']:
  a,z=int(x['start'],16),int(x['end_exclusive'],16);f,p,n=next((f,p,n) for f,p,n in sections if p<=a<z<=p+n);assert sha(b[f+a-p:f+z-p])==x['sha256']
  if a==0x8061e2b8:assert b[f+a-p:f+z-p]==b'%s_%d\0\0\0'
 for name,x in m['fonts'].items():
  raw=(fonts/name).read_bytes();assert sha(raw)==x['sha256'] and raw[:32].hex()==x['raw_res_header_hex'];q=N.parse(raw)
  assert (q['ps'],q['pc'],q['rh'])==(x['page_size'],x['page_count'],x['render_height']) and [len(pg) for pg in q['pages']]==x['mips_each'];assert list(q['entries'][-1])==x['footer_entry'] and nlg_hash(x['outer_name'])==q['entries'][-1][0]
  for pg,(hh,o,z) in zip(x['pages'],q['entries'][:-1]):
   head=raw[o*32:o*32+112];i=pg['ordinal'];assert hh==int(pg['outer_hash'],16)==nlg_hash(x['outer_name']+'_'+str(i));assert int.from_bytes(head[:4],'big')==int(pg['inner_hash'],16)==nlg_hash(x['inner_name']+'_'+str(i));assert (o,z)==(pg['offset_units_32'],pg['size']) and head.hex()==pg['raw_header_hex'] and head[0x34:0x38].hex()==pg['opaque_34']
  assert f"{nlg_hash(x['outer_name']+'_'+str(q['pc']+1)):08x}"==x['hypothetical_next_outer_hash'] and f"{nlg_hash(x['inner_name']+'_'+str(q['pc']+1)):08x}"==x['hypothetical_next_inner_hash']
 assert len(m['fonts'])==5 and len(m['unresolved'])==2
 print('SOURCE EVIDENCE HATA 0:',len(m['fonts']),'native font sources;',len(m['ranges']),'DOL slice hashes; 8 actual page identities; no new page produced; opaque fields unresolved.')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--dol',type=Path,default=BASE/'font_parser_source/sys/main.dol');ap.add_argument('--fonts',type=Path,default=BASE/'kaynak/DATA/files/art/FE/fonts');a=ap.parse_args();verify(a.dol,a.fonts)
