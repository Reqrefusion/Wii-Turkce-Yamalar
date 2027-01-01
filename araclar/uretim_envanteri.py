#!/usr/bin/env python3
"""Inventory of tracked, reproducible Wii translation inputs (never copies game sources)."""
from __future__ import annotations
import argparse, csv, json, re, subprocess
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ID=re.compile(r"\[([A-Z0-9]{6})\]")
LANG={"FR","FRA","DE","GER","GE","IT","ITA","ES","SPA","SP","NL","JA","JP","JPN","CHN","TW","KOR","RU","KR","CN","US","UK","PT","PTBR","EU_FRENCH","EU_FRA","US_FRA","US_SPA","EU_ITA","EU_GER","EU_SPA","EU_NED","EU_GERMAN","EU_ITALIAN","EU_SPANISH","EU_DUTCH","JP_JAPANESE","US_ENGLISH","DA","DANISH","PL","POLISH","RUSSIAN","ENGL","JAPN","GERM","FREN","SPAN","ITAL","UKEN","KORE","NAFR","NASP","DUTCH","US_FRENCH","US_SPANISH","FRENCHEU","FRENCHUS","GERMANEU","ITALIANEU","JAPANESE","KOREAN","SPANISHEU","SPANISHUS","FRAEU","GEREU","ITAEU","SPAEU","FRENCH","GERMAN","ITALIAN","SPANISH","PORTUGUESE","CHINESE","ENGLISH_USA","FRENCH_EUR","FRENCH_USA","SPANISH_EUR","SPANISH_USA","GERMAN_EUR","ITALIAN_EUR","NO","SV","FI","MEXICAN","EN_0A","BRI","FRN","GER","ITA","JPN"}

def columns(p):
    try:
        with p.open(encoding="utf-8-sig",newline="") as f:
            line=f.readline(); sep="\t" if p.suffix.lower()==".tsv" else max((",",";","\t","|"),key=line.count)
            return {v.strip().upper() for v in next(csv.reader([line],delimiter=sep))}
    except (OSError,UnicodeError,StopIteration,csv.Error):return set()

def scan(root=ROOT):
    paths=subprocess.check_output(["git","ls-files","-z"],cwd=root).decode("utf-8").split(chr(0));groups=defaultdict(list)
    for s in paths:
        top,sep,rest=s.partition("/")
        if sep and ID.search(top):groups[top].append(rest)
    result=[]
    for top,files in sorted(groups.items()):
        patch_xml=[f for f in files if f.startswith("yama/riivolution/") and f.endswith(".xml")]
        tables=[f for f in files if f.startswith("ceviri/") and Path(f).suffix.lower() in {".csv",".tsv"}]
        multi=[]; languages=set()
        for f in tables:
            c=columns(root/top/f);other=c&LANG
            # Native comparison tables may use region-qualified locales or TEXT
            # suffixes. Match only actual value fields, not *_STATE / *_HASH.
            source_en=bool({"EN","ENGLISH","EU_ENGLISH","EU_ENG","US_ENG","SOURCE","ORIGINAL","EN_US","EN_UK","EN_TEXT","NTSC_EN","PAL_EN","EN_PAL","EN_NTSC","ENGL","ENGLISHEU","ENGLISHUS","ENGEU","ENGLISH_EUR","ENGLISH_USA","EN_0801","EN_0803","ENG","_US","_UK","EN_CANONICAL_SOURCE"}&c)
            source_jp=bool({"JA","JP","JPN"}&c)
            if Path(f).name.startswith("dil_karsilastirma") and Path(f).suffix==".csv" and not Path(f).name.endswith(("_fiziksel.csv","_native.csv","_eula.csv","_yardimci.csv","_legacy.csv")):
                other|={v for v in c if re.fullmatch(r"(?:PAL|NTSC)_(?:FR|DE|IT|ES|NL|JP|PT|UK|RU|KR|CN)",v)}
                other|={v for v in c if re.fullmatch(r"(?:FR|DE|IT|ES|NL|JP|PT|UK|RU|KR|CN|SP)_TEXT",v)}
                other|=c&{"EN_UK","UF","UE","EN_NTSC","FR_PAL","FR_NTSC","ES_PAL","ES_NTSC","ENGLISHUS","US_ENGLISH"}
                other|={v for v in c if re.fullmatch(r"LID_[0-9A-F]{2,4}",v)}
                source_en=source_en or any(re.fullmatch(r"EN_(?:ID[0-9A-F]+|C[0-9]+)",v) for v in c)
                other|={v for v in c if re.fullmatch(r"_(?:UK|DE|ES|FR|IT|NL|JP)",v)}
                other|={v for v in c if re.fullmatch(r"(?:FR|DE|IT|ES|NL|JP)_HISTORICAL_SOURCE",v)}
                other|={v for v in c if re.fullmatch(r"(?:FR|DE|IT|ES|NL|JP)_C[0-9]+",v)}
            if not source_en and source_jp:other-= {"JA","JP","JPN"}
            comparison=Path(f).name.startswith("dil_karsilastirma") and Path(f).suffix==".csv" and not Path(f).name.endswith(("_fiziksel.csv","_native.csv","_eula.csv","_yardimci.csv","_legacy.csv"))
            if other and (comparison or {"TR","TURKISH","TR_TURKISH","TURKCE","TR_TEXT"}&c) and (source_en or source_jp):
                multi.append(f);languages.update(other)
        assets=[f for f in files if f.startswith(("varliklar/","kaynaklar/"))]
        corpora=[]
        for f in assets:
            if f.endswith("/native_alignment.csv") and {"LOCALE","ROLE","SOURCE_TEXT"}<=columns(root/top/f):
                with (root/top/f).open(encoding="utf-8-sig",newline="") as cf:
                    locale_set={row["locale"] for row in csv.DictReader(cf) if row["role"]=="localized_source"}
                if locale_set:
                    corpora.append(f);languages.update(locale_set)
            if f.endswith("/native_aligned.csv") and {"LOCALE_SLOT","ROLE","TEXT_SHA256"}<=columns(root/top/f):
                with (root/top/f).open(encoding="utf-8-sig",newline="") as cf:
                    locale_set={row["locale_slot"] for row in csv.DictReader(cf) if row["role"]=="source_order_locale_slot"}
                if locale_set:
                    corpora.append(f);languages.update(locale_set)
            if f.endswith("/native_aligned.csv") and ({"LOCALE","NATIVE_ORDINAL","STATUS"}<=columns(root/top/f) or {"LOCALE","ORDINAL","CLASSIFICATION","TEXT"}<=columns(root/top/f)):
                with (root/top/f).open(encoding="utf-8-sig",newline="") as cf:
                    locale_set={row["locale"] for row in csv.DictReader(cf) if row["locale"]}
                if len(locale_set)>1:
                    corpora.append(f);languages.update(locale_set)
        # Exact schemas of native proof tables: do not confuse HOME SDK
        # multilingual text or graphic transcriptions with main-game text.
        auxiliary=[]; graphic=[]; aux_lang=set(); graphic_lang=set()
        for f in tables+assets:
            n=Path(f).name
            if f.endswith("caption_source_locales/manifest.json"):
                d=json.loads((root/top/f).read_text(encoding="utf-8"))
                rows=d.get("records",[])
                banks=d.get("banks",{})
                if rows and len(banks)>1 and any(r.get("mask") for r in rows):
                    graphic.append(f);graphic_lang.update(banks)
            if Path(f).suffix.lower() not in {".csv",".tsv"}:continue
            c=columns(root/top/f)
            if n=="dil_karsilastirma.csv" and {"EN_DISPLAY","FR_DISPLAY","FR_RAW_HEX","EN_RAW_HEX"}<=c:
                multi.append(f);languages.update(v.removesuffix("_DISPLAY") for v in c if v.endswith("_DISPLAY") and v not in {"EN_DISPLAY"})
            if n=="dil_karsilastirma.csv" and {"EN_SOURCE_TEXT","FR_SOURCE_TEXT","EN_RAW_VALUE_HEX","FR_RAW_VALUE_HEX"}<=c:
                multi.append(f);languages.update(v.removesuffix("_SOURCE_TEXT") for v in c if v.endswith("_SOURCE_TEXT") and v!="EN_SOURCE_TEXT")
            if n=="dil_home_fiziksel.csv" and {"LANGUAGE","TEXT","RAW_HEX"}<=c: col="language"
            elif n=="dil_home_sdk.csv" and {"SOURCE_LANGUAGE","SOURCE_VALUE","RAW_UTF16BE_HEX"}<=c: col="source_language"
            elif n=="home_source_only.csv" and {"LOCALE","TEXT","CONTROL_HEX"}<=c: col="locale"
            elif n=="home_source_only.csv" and {"LOCALE_BY_ACTUAL_SOURCE_TEXT","TEXT","CONTROL_CHARS_JSON"}<=c: col="locale_by_actual_source_text"
            else:col=None
            if col:
                with (root/top/f).open(encoding="utf-8-sig",newline="") as cf:
                    keys={r[col] for r in csv.DictReader(cf) if r.get(col)}
                if len(keys)>1:auxiliary.append(f);aux_lang.update(keys)
            if n=="dil_gorsel_tanik.csv" and {"LANGUAGE","OBSERVED_TEXT","SOURCE_TEXTURE_SHA256"}<=c:
                with (root/top/f).open(encoding="utf-8-sig",newline="") as cf:
                    keys={r["language"] for r in csv.DictReader(cf) if r.get("language") and r.get("observed_text")}
                if len(keys)>1:graphic.append(f);graphic_lang.update(keys)
        tools=[f for f in files if f.startswith("araclar/") and f.endswith(".py")]
        result.append({"id":ID.search(top).group(1),"project":top,"patch_xml":len(patch_xml),"producer":"araclar/yama_uret.py" in files,"independent_validator":"araclar/dogrula.py" in files,"translation_tables":len(tables),"native_source_proof":any(Path(f).name in {"dil_kaynaklari.json","dil_bdat_kaynaklari.json","dil_script_kaynaklari.json","dil_kaynak.json","nloc_manifest.json","viv_manifest.json"} or f.endswith("source_comparison/manifest.json") or f.endswith("dil_karsilastirma/manifest.json") for f in files),"multilingual_tables":sorted(set(multi)),"multilingual_source_corpora":corpora,"auxiliary_language_tables":auxiliary,"auxiliary_languages":sorted(aux_lang),"graphic_language_tables":graphic,"graphic_languages":sorted(graphic_lang),"source_language_columns":sorted(languages),"editable_asset_files":len(assets),"editable_raster_files":sum(Path(f).suffix.lower() in {".png",".pgm",".bmp",".tif",".tiff",".svg"} for f in assets),"editable_asset_bytes":sum((root/top/f).stat().st_size for f in assets if (root/top/f).is_file()),"game_local_python_tools":len(tools)})
    total={"projects":len(result),"patched":sum(bool(x["patch_xml"]) for x in result),"patched_with_both_tools":sum(bool(x["patch_xml"]) and x["producer"] and x["independent_validator"] for x in result),"projects_with_multilingual_tables":sum(bool(x["multilingual_tables"] or x["multilingual_source_corpora"]) for x in result),"projects_with_native_source_proof":sum(x["native_source_proof"] for x in result),"projects_with_auxiliary_languages":sum(bool(x["auxiliary_language_tables"]) for x in result),"projects_with_graphic_languages":sum(bool(x["graphic_language_tables"]) for x in result),"projects_with_editable_assets":sum(bool(x["editable_asset_files"]) for x in result),"editable_asset_files":sum(x["editable_asset_files"] for x in result),"projects_with_editable_rasters":sum(bool(x["editable_raster_files"]) for x in result),"editable_raster_files":sum(x["editable_raster_files"] for x in result),"editable_asset_bytes":sum(x["editable_asset_bytes"] for x in result)}
    return {"note":"Counts refer to tracked tables and native source corpora, not total source language availability or runtime coverage; individual source tables mark missing and empty locales. Native locale presence is verified separately. Big original WBFS/ISO archives are not stored.","summary":total,"projects":result}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--json",type=Path);args=ap.parse_args();r=scan();print(json.dumps(r["summary"],ensure_ascii=False,indent=2))
    if args.json:args.json.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
