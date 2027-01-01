"""RVYP52 source-only ordinary menu/settings localisation. Combat/weapon text never decoded."""
from pathlib import Path
import argparse,collections,csv,hashlib,io,json,re,zlib,subprocess
G=Path(__file__).resolve().parents[1]
BASE=Path.home()/"AppData/Local/Temp/opencode/wii/RVYP52"
PATCH=G/"yama/riivolution/RVYP52/files/english"
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv";PHYS=G/"ceviri/dil_karsilastirma_fiziksel.csv"
# Explicit non-weapon, non-combat, non-tactical ordinary interface allowlist.
SUFFIX="""
ALLOW_DOWNLOAD APPLY_LANGUAGE_CHANGE APPLY_LANGUAGE_SETTINGS APPLY_SETTINGS ARE_YOU_SURE_QUIT A_PROFILE_WITH_THE_SAME_NAME_ALREADY_EXISTS
BACK BACKTOGAME BRIGHTNESS BRIGHTNESS1 BRIGHTNESS_BARELY_VISIBLE BRIGHTNESS_DESC1 BRIGHTNESS_DESC2 BRIGHTNESS_EASILY_VISIBLE BRIGHTNESS_NOT_VISIBLE
CANCEL CAN_NOT_CHANGE_SETTINGS CINEMATICS_VOLUME CONNECTING_DW CONNECTING_TO_LOBBY CONNECTION CONNECTION_COLON CONNECTION_TYPE
CONTINUE CONTINUEGAME_NOSAVE CONTINUE_QUIT CONTINUE_SAVING CONTROLLER_DISCONNECTED CONTROLLER_VIBRATION CONTROLS_OPTIONS
CREATE_ONLINE_PLAYER_PROFILE CREATE_PLAYER_PROFILE CREATING_PROFILE DELETE_PROFILE DELETING_PROFILE DEL_SEL_SAVEGAME
DISCONNECT DOWNLOADING DOWNLOADING_ACCOUNT_DATA DOWNLOADING_GAME_SETTINGS DOWNLOAD_AUTOUPDATE_PATCH DW_ERROR_CANNOTCONNECT
EFFECTS_VOLUME ERROR_CREATING_PROFILE ERROR_DELETING_PROFILE EXIT LANGUAGE LANGUAGE_CHANGE_AND_RETURN LOAD LOADGAME LOADING_DOTS
LOAD_LAST_SAVE LOAD_SELECTED_GAME MAIN_MENU MASTER_VOLUME MUSIC_VOLUME NEED_ONLINE_PLAYER_PROFILE NEED_PLAYER_PROFILE
NO NONE NOTICE NOTICE_CAP NOT_FRIENDS_YET NOT_USED NO_SELF_REQUEST_ALLOWED OK OPTIONS OPTIONS_CONTROLS OPTIONS_CONTROLS_CAP
OPTIONS_SYSTEM OPTIONS_UPPER_CASE PAUSED PAUSED_CAP PROFILE_CREATE_TOO_MANY PROFILE_CREATION_FAILED PROFILE_DELETION_FAILED
PROFILE_LEN_INCORRECT QUICK_LOAD QUICK_OPTIONS QUICK_SAVE QUIT QUIT_CURRENT_GAME QUIT_NO_SAVE QUIT_TEXT_1 READING_SAVE_DEVICE
RECOMMENDED_VIDEO_SETTINGS RESELECT_SAVE_DEVICE RESUMEGAME RESUMEGAME_CAP RESUMEGAME_NOSAVE RESUMEGAME_Q RESUME_CREDITS
RESUME_CREDITS_CAP RETRY_SAVE RETURN SAVE SAVEAS SAVEDATA_CORRUPTED SAVEGAMELIST SAVELOADGAME SAVEQUIT_TEXT_1 SAVEQUIT_TEXT_2
SAVEQUIT_TEXT_3 SAVEQUIT_TEXT_4 SAVEQUIT_TEXT_5 SAVEQUIT_TEXT_6 SAVEQUIT_TEXT_WITHOUT_DEVICE_CHANGE SAVEQUIT_TEXT_WITH_DEVICE_CHANGE
SAVE_AND_QUIT SAVE_CORRUPTED SAVE_DEVICE SAVE_ERROR SAVE_ERROR_NOW_OKAY SAVE_INTERACT SELECT_ONLINE_PROFILE SELECT_PROFILE
SELECT_SAVE_DEVICE SETTINGS SETTINGS_AND_RETURN SETTINGS_WILL_BE_APPLIED_NEXT_TIME SETTINGS_WILL_BE_REAPPLIED SFX_VOLUME
SHOWAUTOSAVES SHOWMANUALSAVES SPLIT_SCREEN_SIGNIN SUBTITLES TEXTURE_SETTINGS THIS_WILL_APPLY_VIDEO THIS_WILL_RESTORE_ALL_SETTINGS
VIDEO_MODE VOICE_VOLUME VOIP_VOLUME VOLUME YES YOUR_NETWORK_SETTINGS YOUR_SETTINGS_ARE_NOW_SET
""".split()
ALLOW={("MENU_"+v).encode("ascii") for v in SUFFIX}
TOKEN=re.compile(rb"\^[0-9]|&&[0-9]+|%[0-9.]*[a-zA-Z]|[\x00-\x1f\x7f-\x9f]")
TRMAP={0x81:"ğ",0x8d:"Ğ",0x8f:"ı",0x90:"İ",0x9d:"ş",0x9e:"Ş"} # source-game display aliases; selected output raw is authoritative
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def csv_bytes(fields,rows):
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")
def zone(b):
    assert b[:12]==b"IWffu100\0\0\x01\x9b"
    d=zlib.decompressobj();z=d.decompress(b[12:]);assert d.eof
    return z
def scan(z,patched=False):
    result=collections.defaultdict(list);i=0;other=0
    while True:
        i=z.find(b"\xff"*8,i)
        if i<0:break
        a=i+8;e=z.find(b"\0",a)
        if 0<=e-a<4000:
            k=e+1;q=z.find(b"\0",k)
            if 0<q-k<150 and z[k:q] in ALLOW:
                key=z[k:q].decode("ascii")
                raw=z[a:e];text="".join(TRMAP.get(x,chr(x)) for x in raw) if patched else raw.decode("latin1")
                if not patched:assert text.encode("latin1")==raw
                assert z[i:q+1]==b"\xff"*8+raw+b"\0"+key.encode("ascii")+b"\0"
                ctrl=j([[m.start(),m.group().hex()] for m in TOKEN.finditer(raw)])
                result[key].append({"native_key":key,"record_offset":i,"text_offset":a,"byte_length":len(raw)+1,"raw_value_hex":raw.hex(),"text":text,"controls_hex":ctrl,"key_offset":k})
                i=q+1;continue
        i+=1
    return result
def get(lang,name):
    root=BASE/("control-audit/DATA/files" if name.startswith("code_post") else "locale_audit/files")
    return root/lang/name
def create():
    m={"game":"RVYP52","scope":"ordinary non-combat display/audio/language/save/profile/connection menu key allowlist; not weapon/combat/tutorial or gameplay text","identity":"same native ASCII localize key and FastFile basename, unique occurrence only; raw marker+value+NUL+key byte proof","sources":[],"missing":["DE","IT","ES","JP","NL"],"allowlist":sorted(x.decode("ascii") for x in ALLOW)}
    rows=[];phys=[];duplicates=0
    for name in ("code_post_gfx.ff","code_post_gfx_mp.ff","ui.ff","ui_mp.ff"):
        bank={}
        for lang,folder in (("EN","english"),("FR","french")):
            p=get(folder,name);b=p.read_bytes();z=zone(b);r=scan(z)
            m["sources"].append({"locale":lang,"FST":"/"+folder+"/"+name,"source_sha256":sha(b),"source_bytes":len(b),"decoded_zone_sha256":sha(z),"selected_ordinary_occurrences":sum(map(len,r.values()))})
            bank[lang]=r
            for key,arr in r.items():
                for x in arr:phys.append({"locale":lang,"FST":"/"+folder+"/"+name,"match_state":"unique" if len(arr)==1 else "uncertain_duplicate",**x})
        patch=PATCH/name
        current=scan(zone(patch.read_bytes()),True) if patch.is_file() else {}
        for key in sorted(set(bank["EN"])|set(bank["FR"])):
            row={"FastFile":name,"native_key":key}
            for lang in ("EN","FR"):
                arr=bank[lang].get(key,[])
                if len(arr)!=1:
                    row[lang+"_state"]="missing_key" if not arr else "uncertain_duplicate"
                    duplicates+=len(arr)>1
                    continue
                x=arr[0];row[lang]=x["text"];row[lang+"_state"]="active" if x["text"] else "active_empty"
                for field in ("record_offset","text_offset","byte_length","raw_value_hex","controls_hex","key_offset"):row[lang+"_"+field]=x[field]
            cp=current.get(key,[])
            row["TR_EXISTING_PATCH"]=cp[0]["text"] if len(cp)==1 else ""
            row["TR_state"]="existing_patch" if len(cp)==1 else "not_matched"
            rows.append(row)
    fields=["FastFile","native_key","TR_EXISTING_PATCH","TR_state"]
    for lang in ("EN","FR"):fields += [lang]+[lang+"_"+f for f in ("state","record_offset","text_offset","byte_length","raw_value_hex","controls_hex","key_offset")]
    m["counts"]={"selected_unique_file_keys":len(rows),"selected_physical_source_occurrences":len(phys),"uncertain_duplicate_groups":duplicates}
    return csv_bytes(fields,rows),csv_bytes(list(phys[0]),phys),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe"
        wbfs=Path(r"E:\wbfs\Call of Duty (Wii) UK FR [RVYP52]\RVYP52.wbfs")
        for names,dest in ((("code_post_gfx.ff","code_post_gfx_mp.ff"),BASE/"control-audit/DATA"),(("ui.ff","ui_mp.ff"),BASE/"locale_audit")):
            selected=[v for lang in ("english","french") for name in names for v in ("--files",f"+/files/{lang}/{name}")]
            subprocess.run([str(wit),"extract",str(wbfs),"--dest",str(dest),"--overwrite","--psel","DATA",*selected],check=True)
    if not (a.export or a.check):return
    table,physical,manifest=create();files=((OUT,table),(PHYS,physical),(MAN,manifest))
    if a.export:
        if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
        for p,b in files:p.write_bytes(b)
    if a.check:
        for p,b in files:assert p.read_bytes()==b
    print("DIL HATA0 ordinary UI",json.loads(manifest)["counts"])
if __name__=="__main__":main()