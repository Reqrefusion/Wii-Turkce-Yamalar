"""Source-proof ordinary USA UI records; no gameplay or media banks exported."""
from ff_codec import *
import argparse,io
FILES=('code_post_gfx.ff','code_post_gfx_mp.ff','code_post_gfx_zombie.ff','frontend.ff','common.ff','common_zombie.ff','ui_mp.ff','ui_zombie.ff')
KEYS=set(["MENU_ACCEPT","MENU_APPLY_LANGUAGE_CHANGE","MENU_APPLY_LANGUAGE_SETTINGS","MENU_APPLY_SETTINGS","MENU_AUDIO","MENU_AUDIO_SETTINGS_CAPS","MENU_AUDIO_SETTINGS_DESC","MENU_A_PROFILE_WITH_THE_SAME_NAME_ALREADY_EXISTS","MENU_BACK","MENU_BRIGHTNESS","MENU_BRIGHTNESS1","MENU_BRIGHTNESS_BARELY_VISIBLE","MENU_BRIGHTNESS_CAPS","MENU_BRIGHTNESS_DESC","MENU_BRIGHTNESS_DESC1","MENU_BRIGHTNESS_EASILY_VISIBLE","MENU_BRIGHTNESS_NOT_VISIBLE","MENU_CANCEL","MENU_CANCEL_CAPS","MENU_CAN_NOT_CHANGE_SETTINGS","MENU_CINEMATICS_VOLUME_CAPS","MENU_CINEMATICS_VOLUME_DESC","MENU_CLICK_TO_CONTINUE","MENU_CONNECTION","MENU_CONNECTION_COLON","MENU_CONNECTION_TYPE","MENU_CONTINUE","MENU_CONTINUE_CAPS","MENU_CONTINUE_SAVING","MENU_CONTROLLER_DISCONNECTED","MENU_CONTROLLER_VIBRATION_CAPS","MENU_CONTROLLER_VIBRATION_DESC","MENU_CREATE_ONLINE_PLAYER_PROFILE","MENU_CREATE_PLAYER_PROFILE","MENU_CREATING_PROFILE","MENU_DELETE_PROFILE","MENU_DELETING_PROFILE","MENU_DISPLAY","MENU_DOWNLOADING","MENU_DOWNLOADING_ACCOUNT_DATA","MENU_ERROR","MENU_ERROR_CAPS","MENU_ERROR_CREATING_PROFILE","MENU_ERROR_DELETING_PROFILE","MENU_EFFECTS_VOLUME","MENU_FULLSCREEN","MENU_FULLSCREEN_CAPS","MENU_LANGUAGE","MENU_LANGUAGE_CHANGE_AND_RETURN","MENU_LOADING_DOTS","MENU_MAIN_MENU_CAPS","MENU_MASTER_VOLUME_CAPS","MENU_MASTER_VOLUME_DESC","MENU_MONO","MENU_MUSIC_VOLUME_CAPS","MENU_MUSIC_VOLUME_DESC","MENU_NEED_ONLINE_PLAYER_PROFILE","MENU_NEED_PLAYER_PROFILE","MENU_NO","MENU_NO_CAPS","MENU_NONE","MENU_NOTICE","MENU_NOTICE_CAPS","MENU_OK","MENU_OPTIONS_AUDIO","MENU_OPTIONS_AUDIO_SETTINGS_TITLE","MENU_OPTIONS_BRIGHTNESS_TITLE","MENU_OPTIONS_DISPLAY","MENU_PRESS_START_TO_CONTINUE","MENU_PROFILE_CREATE_TOO_MANY","MENU_PROFILE_CREATION_FAILED","MENU_PROFILE_DELETION_FAILED","MENU_PROFILE_LEN_INCORRECT","MENU_PROFILE_WARNING","MENU_READING_SAVE_DEVICE_CAPS","MENU_RESELECT_SAVE_DEVICE","MENU_RETRY_SAVE","MENU_SAVE","MENU_SAVEAS","MENU_SAVED_CAPS","MENU_SAVE_CORRUPTED","MENU_SAVE_DEVICE","MENU_SAVE_ERROR","MENU_SAVE_ERROR_NOW_OKAY","MENU_SAVE_INFORMATION","MENU_SAVE_INFORMATION_CAPS","MENU_SCREEN_REFRESH_RATE","MENU_SCREEN_REFRESH_RATE_CAPS","MENU_VOIP_VOLUME_CAPS","MENU_VOIP_VOLUME_DESC","MENU_WARNING_AUTOSAVE","MENU_WARNING_NO_SAVE_DEVICE","MENU_WARNING_SELECTSAVEDEVICE","MENU_YES","MENU_YES_CAPS","MENU_YOUR_NETWORK_SETTINGS","MENU_YOUR_SETTINGS_ARE_NOW_SET","PLATFORM_BACK_BUTTON","PLATFORM_CANCEL","PLATFORM_CANCEL_BUTTON","PLATFORM_CLICK_TO_CONTINUE","PLATFORM_CONTINUE","PLATFORM_CONTROLLER","PLATFORM_CONTROLLER_DISCONNECTED","PLATFORM_CONTROLLER_REMOVED","PLATFORM_CREATE_PLAYER_PROFILE","PLATFORM_CREATE_SAVE_DATA","PLATFORM_DELETE_PROFILE","PLATFORM_DELETE_PROFILE_AREYOUSURE","PLATFORM_DISCONNECTED_FROM_SERVER","PLATFORM_DISCONNECT_INTERNET","PLATFORM_ERROR_CODE","PLATFORM_ERR_SAVEGAME_BAD","PLATFORM_KEYBOARD_CANCEL","PLATFORM_KEYBOARD_OK","PLATFORM_LOADING","PLATFORM_NEED_PLAYER_PROFILE","PLATFORM_NINTENDO_WIFI_CONNECTION","PLATFORM_NO","PLATFORM_NOSAVE_PROFILE_NAME","PLATFORM_NOW_SAVING","PLATFORM_NO_SAVEDATA","PLATFORM_NO_SD_CARD","PLATFORM_NO_SD_MESSAGE","PLATFORM_NO_SPACE","PLATFORM_OK","PLATFORM_PLAYER_PROFILE_CREATE","PLATFORM_PRESS_A_TO_CONTINUE","PLATFORM_PRESS_B_TO_CONTINUE","PLATFORM_PRESS_START_TO_CONTINUE_WII","PLATFORM_PROFILE_CAPS","PLATFORM_PROFILE_DATA","PLATFORM_PROFILE_EMPTY","PLATFORM_PROFILE_INVALID_NAME","PLATFORM_PROFILE_INVALID_NAME_PIXELS","PLATFORM_PROFILE_NO_SAVEDATA_DESC","PLATFORM_PROFILE_RENAME_FAILED","PLATFORM_READING_SAVE_DEVICE","PLATFORM_READING_SAVE_DEVICE_CAPS","PLATFORM_REINSERT_CONTROLLER","PLATFORM_RENAME_PLAYER_PROFILE","PLATFORM_RESELECT_SAVE_DEVICE","PLATFORM_SAVE_AND_QUIT","PLATFORM_SAVE_ERROR","PLATFORM_SAVE_ERROR_NOW_OKAY","PLATFORM_SELECT_PROFILE","PLATFORM_SELECT_SAVE_DEVICE","PLATFORM_SELECT_SAVE_DEVICE_CAPS","PLATFORM_SELECT_SAVE_DEVICE_DESC","PLATFORM_SETTINGS","PLATFORM_SUBTITLES","PLATFORM_SUBTITLES_CAP","PLATFORM_UNABLE_SAVE","PLATFORM_UNKNOWN_CONTROLLER","PLATFORM_WIIERROR1","PLATFORM_WIIERROR2","PLATFORM_WIIERROR3","PLATFORM_WIIERROR4","PLATFORM_WIIERROR5","PLATFORM_WIIERROR6","PLATFORM_WIIERROR7","PLATFORM_WIIERROR8","PLATFORM_WIIMOTE_LOST_CONNECTION","PLATFORM_YES"])
HOME=Path.home()/'AppData/Local/Temp/opencode/wii/SC7E52/home/DATA/files'
OUT=G/'ceviri'
def sha(b):return hashlib.sha256(b).hexdigest()
def csv_data(rows):
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode('utf-8')
def control_raw(v):
 result=[]
 # FF raw C0/0x7f..0x9f/0xff; textual format markers and real CR/LF.
 for i,b in enumerate(v):
  if b<32 or 127<=b<160 or b==255:result.append((i,bytes([b]).hex()))
 for m in re.finditer(rb'&&\d+|\^[0-9]|%(?:\d+\$)?[-+0 #]*\d*(?:\.\d+)?[a-zA-Z%]|\[\{[^}]+\}\]',v):result.append((m.start(),m.group().hex()))
 return json.dumps(sorted(result),separators=(',',':'))
def home_export():
 rows=[];meta=[];cols=('JP','EN','DE','FR','ES','IT','NL','ZH','EN_variant','KO')
 for path,h in sorted(json.loads((OUT/'home_sources.json').read_text(encoding='utf-8')).items()):
  if not path.endswith('.csv'):continue
  raw=(HOME/path).read_bytes();assert sha(raw)==h and raw[:2]==b'\xfe\xff'
  norm=raw.replace(b'\r\n',b'\n');assert norm.replace(b'\n',b'\r\n')==raw
  t=norm[2:].decode('utf-16be');parsed=list(csv.reader(io.StringIO(t,newline=''),delimiter='\t'))
  lex=list(re.finditer(r'"(?:[^"]|"")*"[ ]*(?=\t|\r\n|$)',t));assert len(lex)==sum(map(len,parsed));i=0
  spans=[]
  for j,cols_row in enumerate(parsed):
   for c,text in enumerate(cols_row):
    m=lex[i];i+=1;q=len((b'\xfe\xff'+t[:m.start()].encode('utf-16be')).replace(b'\n',b'\r\n'));rb=m.group().encode('utf-16be').replace(b'\n',b'\r\n')
    assert raw[q:q+len(rb)]==rb and list(csv.reader(io.StringIO(m.group()),delimiter='\t'))==[[text]]
    markers=[(len(text[:z.start()].encode('utf-16be')),z.group().encode('utf-16be').hex())for z in re.finditer(r'[\r\n\t]|①|②|\?',text)]
    rows.append({'path':path,'row':j,'column':c,'language':cols[c],'raw_offset':q,'raw_hex':rb.hex(),'text':text,'normalized_utf16_controls':json.dumps(markers,separators=(',',':'))})
    spans.append((q,rb))
  rebuilt=bytearray(raw)
  for q,b in spans:rebuilt[q:q+len(b)]=b
  assert rebuilt==raw
  meta.append({'path':path,'sha256':h,'bytes':len(raw),'rows':len(parsed),'columns':len(parsed[0]),'source_encoding':'UTF16BE with raw 0A->0D0A expansion'})
 return rows,meta
def make():
 manifest=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));canon={};first={}
 for p in (OUT/'metin.csv',):
  for i,r in enumerate(csv.DictReader(p.open(encoding='utf-8-sig',newline=''))):
   assert r['EN'] not in canon;canon[r['EN']]=(p.name,i,r['key'],r['file'],int(r['max_bytes']),int(r['occ']))
 fst=(G.parent/'raporlar/dosya-listeleri/SC7E52.txt').read_bytes();fst_names=fst.decode('utf-8-sig').splitlines()
 assert 'DATA/files/english/'in fst_names
 assert not any(x.startswith('DATA/files/') and re.search(r'/((?:french|german|italian|spanish|japanese|korean))/$',x,re.I) for x in fst_names)
 rows=[];meta=[];alias=0
 for name in FILES:
  assert 'DATA/files/'+name in fst_names
  b=(SRC/name).read_bytes();m=manifest[name];assert sha(b)==m['sha256']
  z=unpack(b);runs,rr=locate(z);assert [list(x) for x in runs]==m['runs'] and len(rr)==m['assets']
  count=0
  for j,(end,key,v,a,k,st,vo) in enumerate(rr):
   if key not in KEYS:continue
   q=st+8 if v is None else vo+len(v)+1;assert z[q:end]==key.encode('ascii')+b'\0'
   record={'file':name,'asset_ordinal':j,'native_key':key,'record_offset':st,'key_offset':q,'value_offset':vo if vo is not None else '', 'value_ptr':f'{a:08x}','key_ptr':f'{k:08x}','raw_hex':'','EN':'','raw_controls':'[]','canonical_csv':'','canonical_ordinal':'','canonical_key':'','canonical_file':'','canonical_occ':'','status':'unresolved_native_value_pointer'}
   if v is None:alias+=1
   else:
    s=decode(v);assert encode(s)==v and z[vo:vo+len(v)+1]==v+b'\0'
    record.update(raw_hex=(v+b'\0').hex(),EN=s,raw_controls=control_raw(v),status='source_only')
    if s in canon:
     p,jj,ck,cf,size,occ=canon[s];assert size==len(v)
     record.update(canonical_csv=p,canonical_ordinal=jj,canonical_key=ck,canonical_file=cf,canonical_occ=occ,status='canonical_EN_exact')
   rows.append(record);count+=1
  meta.append({'file':name,'compressed_sha256':m['sha256'],'source_zone_sha256':sha(z),'zone_bytes':len(z),'native_runs':runs,'native_asset_count':len(rr),'selected_ordinary_ui':count})
 home,home_meta=home_export()
 counts={'selected_physical':len(rows),'native_keys':len(set(r['native_key']for r in rows)),'inline':sum(r['status']!='unresolved_native_value_pointer'for r in rows),'aliases_unresolved':alias,'canonical_exact':sum(r['status']=='canonical_EN_exact'for r in rows),'source_only':sum(r['status']=='source_only'for r in rows),'home_fields':len(home),'markers':sum(len(json.loads(r['raw_controls']))for r in rows)+sum(len(json.loads(r['normalized_utf16_controls']))for r in home)}
 proof={'scope':'Only explicit ordinary UI keys in eight local original FastFiles; no gameplay/media banks extracted or copied','game_language':'EN (USA source; only English language root verified, other language names in HOME/strap are separate)','fst_inventory_sha256':sha(fst),'files':meta,'home':home_meta,'counts':counts}
 return {'dil_kaynak_ui.csv':csv_data(rows),'dil_home_fiziksel.csv':csv_data(home),'dil_kaynak.json':(json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode('utf-8')},counts
def main():
 p=argparse.ArgumentParser();m=p.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=p.parse_args();files,counts=make()
 for n,d in files.items():
  q=OUT/n
  if a.export:q.write_bytes(d)
  else:assert q.read_bytes()==d,n
 native=collections.defaultdict(list)
 for r in csv.DictReader((OUT/'dil_kaynak_ui.csv').open(encoding='utf-8',newline='')):native[r['file']].append(r)
 for name,rows in native.items():
  z=unpack((SRC/name).read_bytes());rebuilt=bytearray(z)
  for r in rows:
   q=int(r['key_offset']);key=r['native_key'].encode('ascii')+b'\0';assert z[q:q+len(key)]==key
   if r['raw_hex']:
    off=int(r['value_offset']);raw=bytes.fromhex(r['raw_hex']);rebuilt[off:off+len(raw)]=raw
  assert rebuilt==z
 home=collections.defaultdict(list)
 for r in csv.DictReader((OUT/'dil_home_fiziksel.csv').open(encoding='utf-8',newline='')):home[r['path']].append(r)
 for path,rows in home.items():
  b=(HOME/path).read_bytes();rebuilt=bytearray(b)
  for r in rows:
   q=int(r['raw_offset']);raw=bytes.fromhex(r['raw_hex']);rebuilt[q:q+len(raw)]=raw
  assert rebuilt==b
 print('DIL HATA 0',counts)
if __name__=='__main__':main()
