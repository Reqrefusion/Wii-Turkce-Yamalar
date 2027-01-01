"""RJAP52 genuine English/French ordinary UI locales and independent HOME SDK source proof."""
import argparse,collections,csv,hashlib,io,json,re,struct,subprocess
from pathlib import Path
import ff_codec as ff
G=Path(__file__).resolve().parents[1]
BASE=Path.home()/'AppData/Local/Temp/opencode/wii/RJAP52'
NAMES=('code_post_gfx.ff','code_post_gfx_mp.ff','ui.ff','ui_mp.ff')
LANGS=(('EN','english'),('FR','french'))
ALLOW={'MENU_'+x for x in ['ALLOW_DOWNLOAD', 'APPLY_LANGUAGE_CHANGE', 'APPLY_LANGUAGE_SETTINGS', 'APPLY_SETTINGS', 'ARE_YOU_SURE_QUIT', 'A_PROFILE_WITH_THE_SAME_NAME_ALREADY_EXISTS', 'BACK', 'BACKTOGAME', 'BRIGHTNESS', 'BRIGHTNESS1', 'BRIGHTNESS_BARELY_VISIBLE', 'BRIGHTNESS_DESC1', 'BRIGHTNESS_DESC2', 'BRIGHTNESS_EASILY_VISIBLE', 'BRIGHTNESS_NOT_VISIBLE', 'CANCEL', 'CAN_NOT_CHANGE_SETTINGS', 'CINEMATICS_VOLUME', 'CONNECTING_DW', 'CONNECTING_TO_LOBBY', 'CONNECTION', 'CONNECTION_COLON', 'CONNECTION_TYPE', 'CONTINUE', 'CONTINUEGAME_NOSAVE', 'CONTINUE_QUIT', 'CONTINUE_SAVING', 'CONTROLLER_DISCONNECTED', 'CONTROLLER_VIBRATION', 'CONTROLS_OPTIONS', 'CREATE_ONLINE_PLAYER_PROFILE', 'CREATE_PLAYER_PROFILE', 'CREATING_PROFILE', 'DELETE_PROFILE', 'DELETING_PROFILE', 'DEL_SEL_SAVEGAME', 'DISCONNECT', 'DOWNLOADING', 'DOWNLOADING_ACCOUNT_DATA', 'DOWNLOADING_GAME_SETTINGS', 'DOWNLOAD_AUTOUPDATE_PATCH', 'DW_ERROR_CANNOTCONNECT', 'EFFECTS_VOLUME', 'ERROR_CREATING_PROFILE', 'ERROR_DELETING_PROFILE', 'EXIT', 'LANGUAGE', 'LANGUAGE_CHANGE_AND_RETURN', 'LOAD', 'LOADGAME', 'LOADING_DOTS', 'LOAD_LAST_SAVE', 'LOAD_SELECTED_GAME', 'MAIN_MENU', 'MASTER_VOLUME', 'MUSIC_VOLUME', 'NEED_ONLINE_PLAYER_PROFILE', 'NEED_PLAYER_PROFILE', 'NO', 'NONE', 'NOTICE', 'NOTICE_CAP', 'NOT_FRIENDS_YET', 'NOT_USED', 'NO_SELF_REQUEST_ALLOWED', 'OK', 'OPTIONS', 'OPTIONS_CONTROLS', 'OPTIONS_CONTROLS_CAP', 'OPTIONS_SYSTEM', 'OPTIONS_UPPER_CASE', 'PAUSED', 'PAUSED_CAP', 'PROFILE_CREATE_TOO_MANY', 'PROFILE_CREATION_FAILED', 'PROFILE_DELETION_FAILED', 'PROFILE_LEN_INCORRECT', 'QUICK_LOAD', 'QUICK_OPTIONS', 'QUICK_SAVE', 'QUIT', 'QUIT_CURRENT_GAME', 'QUIT_NO_SAVE', 'QUIT_TEXT_1', 'READING_SAVE_DEVICE', 'RECOMMENDED_VIDEO_SETTINGS', 'RESELECT_SAVE_DEVICE', 'RESUMEGAME', 'RESUMEGAME_CAP', 'RESUMEGAME_NOSAVE', 'RESUMEGAME_Q', 'RESUME_CREDITS', 'RESUME_CREDITS_CAP', 'RETRY_SAVE', 'RETURN', 'SAVE', 'SAVEAS', 'SAVEDATA_CORRUPTED', 'SAVEGAMELIST', 'SAVELOADGAME', 'SAVEQUIT_TEXT_1', 'SAVEQUIT_TEXT_2', 'SAVEQUIT_TEXT_3', 'SAVEQUIT_TEXT_4', 'SAVEQUIT_TEXT_5', 'SAVEQUIT_TEXT_6', 'SAVEQUIT_TEXT_WITHOUT_DEVICE_CHANGE', 'SAVEQUIT_TEXT_WITH_DEVICE_CHANGE', 'SAVE_AND_QUIT', 'SAVE_CORRUPTED', 'SAVE_DEVICE', 'SAVE_ERROR', 'SAVE_ERROR_NOW_OKAY', 'SAVE_INTERACT', 'SELECT_ONLINE_PROFILE', 'SELECT_PROFILE', 'SELECT_SAVE_DEVICE', 'SETTINGS', 'SETTINGS_AND_RETURN', 'SETTINGS_WILL_BE_APPLIED_NEXT_TIME', 'SETTINGS_WILL_BE_REAPPLIED', 'SFX_VOLUME', 'SHOWAUTOSAVES', 'SHOWMANUALSAVES', 'SPLIT_SCREEN_SIGNIN', 'SUBTITLES', 'TEXTURE_SETTINGS', 'THIS_WILL_APPLY_VIDEO', 'THIS_WILL_RESTORE_ALL_SETTINGS', 'VIDEO_MODE', 'VOICE_VOLUME', 'VOIP_VOLUME', 'VOLUME', 'YES', 'YOUR_NETWORK_SETTINGS', 'YOUR_SETTINGS_ARE_NOW_SET']}
TOKEN=re.compile(rb'\^[0-9]|&&[0-9]+|%(?:[0-9]+\$)?[-+0 #]*[0-9]*(?:\.[0-9]+)?[A-Za-z%]|[\x00-\x1f\x7f-\x9f]')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def csv_bytes(fields,rows):
 o=io.StringIO(newline='');w=csv.DictWriter(o,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return o.getvalue().encode('utf8')
def fst():
 return set((G.parent/'raporlar/dosya-listeleri/RJAP52.txt').read_text(encoding='utf8').splitlines())
def source(lang,name):
 return BASE/('kaynak' if lang=='english' and name.startswith('code_post') else 'locale_audit/DATA')/'files'/lang/name
def scan(raw):
 z=ff.unpack(raw);runs,rs=ff.locate(z);selected=collections.defaultdict(list)
 for i,(end,key,v,a,b,st,vo) in enumerate(rs):
  if key not in ALLOW or v is None:continue
  # Only these explicit ordinary-interface values are decoded.
  assert a==b==0xffffffff and vo==st+8
  ko=vo+len(v)+1;assert z[st:end]==b'\xff'*8+v+b'\0'+key.encode('ascii')+b'\0'
  text=ff.decode(v);assert ff.encode(text)==v
  selected[key].append(dict(native_key=key,asset_index=i,record_offset=st,text_offset=vo,key_offset=ko,record_end=end,raw_value_hex=v.hex(),source_text=text,controls_hex=j([[m.start(),m.group().hex()] for m in TOKEN.finditer(v)])))
 return selected,dict(source_sha256=sha(raw),source_size=len(raw),zone_sha256=sha(z),localize_assets=len(rs),native_runs=runs,ordinary_source_count=sum(map(len,selected.values())))
def extract():
 f=fst();selected=[f'/files/{lang}/{name}' for _,lang in LANGS for name in NAMES if lang=='french' or name.startswith('ui')]
 assert all('DATA'+x in f for x in selected)
 image=Path('E:/wbfs')/G.name/'RJAP52.wbfs';assert image.is_file()
 args=[str(G.parent/'araclar/wit/wit.exe'),'extract',str(image),'--psel','DATA','--dest',str(BASE/'locale_audit/DATA'),'--overwrite']
 for x in selected:args+=['--files','+'+x]
 subprocess.run(args,check=True)
def home():
 manifest=json.loads((G/'ceviri/home_sources.json').read_text(encoding='utf8'));root=BASE/'home/files';m={};rows=[];rawrows=[]
 f=fst()
 for path,h in manifest.items():
  if not path.endswith('.csv'):continue
  assert 'DATA/files/'+path in f
  b=(root/path).read_bytes();assert sha(b)==h and b[:2]==b'\xfe\xff'
  s=b[2:].decode('utf-16be');assert s.encode('utf-16be')==b[2:]
  stream=io.StringIO(s,newline='');physical=stream.readlines();reader=csv.reader(iter(physical),delimiter='\t')
  start=0;off=2;n=0;count=0
  for i,record in enumerate(reader):
   stop=reader.line_num;segment=''.join(physical[start:stop]).encode('utf-16be')
   assert b[off:off+len(segment)]==segment
   rawrows.append(dict(path=path,native_row=i,byte_offset=off,raw_record_hex=segment.hex()))
   # Physical SDK slots have no per-language header: preserve ordinal and source-proven language.
   labels=('JP','EN','DE','FR','ES','IT','NL','ZH','EN_AUX','KO') if len(record)==10 else ('JP','EN','DE','FR','ES','IT','NL')
   assert len(record)==len(labels)
   for slot,(lang,value) in enumerate(zip(labels,record)):
    rows.append(dict(path=path,native_row=i,slot=slot,source_language=lang,source_value=value,raw_utf16be_hex=value.encode('utf-16be').hex()))
   n+=1;count+=len(record);start=stop;off+=len(segment)
  assert off==len(b) and start==len(physical)
  m[path]=dict(sha256=sha(b),size=len(b),rows=n,cells=count,encoding='UTF-16BE',bom='feff')
 # Source SDK copies are demonstrably identical (not treated as game French/English).
 assert m['hbm/HomeButton2/home.csv']['sha256']==m['hbm/HomeButton3/home.csv']['sha256']
 assert m['hbm/HomeButton2/home_nosave.csv']['sha256']==m['hbm/HomeButton3/home_nosave.csv']['sha256']
 return m,rows,rawrows
def build():
 f=fst();m=dict(game='RJAP52',scope='Only explicit ordinary noncombat display/audio/language/save/profile/connection menu keys; no weapons, gameplay, tactics, combat, technical instructions, music, audio, video content.',source_locale_fst_counts={lang:sum(x.startswith('DATA/files/'+folder+'/') and x.endswith('.ff') for x in f) for lang,folder in LANGS},sources=[],allowlist=sorted(ALLOW),missing_game_locale=['DE','IT','ES','JP','NL'])
 rows=[];phys=[];ct=collections.Counter()
 for name in NAMES:
  bank={}
  for lang,folder in LANGS:
   assert 'DATA/files/'+folder+'/'+name in f
   r,proof=scan(source(folder,name).read_bytes());bank[lang]=r;m['sources'].append(dict(locale=lang,FST='/'+folder+'/'+name,**proof))
   for k,items in r.items():
    for v in items:phys.append(dict(locale=lang,FST='/'+folder+'/'+name,state='unique' if len(items)==1 else 'uncertain_duplicate',**v))
  for k in sorted(set(bank['EN'])|set(bank['FR'])):
   row=dict(FastFile=name,native_key=k)
   for lang,_ in LANGS:
    arr=bank[lang].get(k,[])
    state='missing_key' if not arr else 'uncertain_duplicate' if len(arr)>1 else 'active_empty' if not arr[0]['source_text'] else 'active'
    row[lang+'_state']=state;ct[state]+=1
    if len(arr)==1:
     for kv,v in arr[0].items():
      if kv!='native_key':row[lang+'_'+kv]=v
   rows.append(row)
 fields=['FastFile','native_key']
 for lang,_ in LANGS:fields.extend(lang+'_'+x for x in ('state','source_text','asset_index','record_offset','text_offset','key_offset','record_end','raw_value_hex','controls_hex'))
 hm,hr,hraw=home();m['HOME_SDK']=dict(source_files=hm,physical_cells=len(hr),native_rows=len(hraw),scope='independent SDK source locale slot, not game FF language',slot8='English auxiliary source slot; regional meaning not inferred')
 m['counts']=dict(unique_ordinary_FILE_keys=len(rows),physical_ordinary_source_occurrences=len(phys),states=dict(ct))
 out={'dil_karsilastirma.csv':csv_bytes(fields,rows),'dil_karsilastirma_fiziksel.csv':csv_bytes(list(phys[0]),phys),'dil_home_sdk.csv':csv_bytes(list(hr[0]),hr),'dil_home_sdk_satirlari.csv':csv_bytes(list(hraw[0]),hraw)}
 m['output_sha256']={n:sha(b) for n,b in out.items()}
 out['dil_kaynaklari.json']=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf8')
 return out,m
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--extract',action='store_true');m=ap.add_mutually_exclusive_group();m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.extract:extract()
 if not(a.export or a.check):return
 out,m=build()
 for n,b in out.items():
  p=G/'ceviri'/n
  if a.export:p.write_bytes(b)
  else:assert p.read_bytes()==b,n
 # Independently reconstruct exact original SDK row streams from stored raw records.
 by=collections.defaultdict(list)
 with (G/'ceviri/dil_home_sdk_satirlari.csv').open(encoding='utf8',newline='') as f:
  for r in csv.DictReader(f):by[r['path']].append(r)
 for p,rs in by.items():
  src=bytearray(b'\xfe\xff')
  for i,r in enumerate(rs):
   assert i==int(r['native_row']) and len(src)==int(r['byte_offset']);src.extend(bytes.fromhex(r['raw_record_hex']))
  assert bytes(src)==(BASE/'home/files'/p).read_bytes() and sha(src)==m['HOME_SDK']['source_files'][p]['sha256']
 print('DIL HATA 0 ordinary UI',m['counts'],'HOME',m['HOME_SDK']['physical_cells'])
if __name__=='__main__':main()
