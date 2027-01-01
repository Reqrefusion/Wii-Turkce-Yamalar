#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from uretim_envanteri import ROOT, scan

def render(data):
    stat=data['summary']
    lines=['# Yama üretim girdileri ve kaynak kapsamı','','Bu rapor Git ile izlenen, düzenlenebilir girdileri sayar; çeviri veya cihaz testi tamamlanma oranını göstermez. Kaynak dili alanları oyun içi veriye dayanır.','','- Oyun: {projects}; XML: {patched}; üretici ve bağımsız doğrulayıcı: {patched_with_both_tools}.'.format(**stat),'- Çok dilli kaynak tablosu/arşivi: {projects_with_multilingual_tables}; ayrı native kaynak kanıtı: {projects_with_native_source_proof}; ayrı yardımcı dil arşivi: {projects_with_auxiliary_languages}; görsel dil tanığı: {projects_with_graphic_languages}.'.format(**stat),'- Çalışma arşivi: {projects_with_editable_assets} oyun, {editable_asset_files} dosya; {projects_with_editable_rasters} oyunda {editable_raster_files} raster; {editable_asset_bytes:,} B.'.format(**stat),'','| Oyun | XML | Üretim / denetim | Kaynak dilleri | Yardımcı / grafik dilleri | Native kanıt | Girdi / raster | Yerel araç |','|---|---:|---|---|---|---|---:|---:|']
    for g in data['projects']:
        line=f"| {g['project'].replace('|','/')} | {g['patch_xml']} | {'evet' if g['producer'] else '-'} / {'evet' if g['independent_validator'] else '-'} | {', '.join(g['source_language_columns']) or '-'} | {', '.join(g['auxiliary_languages']) or '-'} / {', '.join(g['graphic_languages']) or '-'} | {'evet' if g['native_source_proof'] else '-'} | {g['editable_asset_files']} / {g['editable_raster_files']} | {g['game_local_python_tools']} |"
        lines.append(line)
    return '\n'.join(lines)+'\n'

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--write',action='store_true'); args=ap.parse_args()
    text=render(scan())
    if args.write: (ROOT/'raporlar'/'URETIM_KAPSAMI.md').write_text(text,encoding='utf-8')
    else: print(text,end='')

if __name__=='__main__': main()
