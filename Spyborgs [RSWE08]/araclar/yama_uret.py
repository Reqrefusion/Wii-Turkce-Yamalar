from pathlib import Path
import sys,csv,json,hashlib,argparse
from lcl_codec import ROOT,SOURCE,BANKS,signature,export_rows,patch_bank
from wad_codec import read_wad,repack
import kayis
from font_native import build_fonts
from home_menu import build_home
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--preview',type=Path);a=ap.parse_args()
 files=sorted((ROOT/'ceviri').glob('metin.csv'));rows=[r for f in files for r in csv.DictReader(f.open(encoding='utf-8-sig',newline=''))];native=export_rows(a.source)
 assert len(rows)==len(native)==1429
 for r,n in zip(rows,native):
  assert all(r[k]==str(n[k]) for k in ('id','adet','ornek','EN')) and r['TR'] and signature(r['EN'])==signature(r['TR'])
 tr={r['EN']:r['TR'] for r in rows};out={};meta={}
 for f in BANKS:
  old=(a.source/'files'/f).read_bytes();new=patch_bank(old,tr);out[f]=new
  w='Global/'+f.removesuffix('.lcl')+'.wad';raw=(a.source/'files'/w).read_bytes();rec,_,_,_=read_wad(raw);get=lambda i:raw[rec[i][2]:rec[i][2]+rec[i][1]]
  assert get(0)==old;arc,home=build_home(ROOT,get(1),get(4));out[w]=repack(raw,{rec[0][0]:new,rec[1][0]:arc,rec[4][0]:home,**kayis.uygula(raw)})
 m1='Global/Globals.mem1';m2='Global/Globals.mem2';out[m1],out[m2],fonts=build_fonts((a.source/'files'/m1).read_bytes(),(a.source/'files'/m2).read_bytes(),a.preview)
 dest=ROOT/'yama/riivolution/RSWE08/files'
 for k,v in out.items():
  p=dest/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v);meta[k]={'source_size':(a.source/'files'/k).stat().st_size,'source_sha256':sha((a.source/'files'/k).read_bytes()),'size':len(v),'sha256':sha(v)}
 report=ROOT/'raporlar';report.mkdir(exist_ok=True);(report/'manifest.json').write_text(json.dumps({'files':meta,'fonts':fonts,'csv':{f.name:sha(f.read_bytes()) for f in files+[ROOT/'ceviri/home.csv',ROOT/'ceviri/home_labels.csv']},'translated':sum(r['TR']!=r['EN'] for r in rows),'physical':sum(int(r['adet']) for r in rows),'physical_changed':sum(int(r['adet']) for r in rows if r['TR']!=r['EN'])},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 sys.path.insert(0,str(ROOT.parent/'araclar'));from riivolution_xml import uret
 uret('RSWE08',ROOT/'yama','Spyborgs Türkçe Yama')
 print('Built',len(out),'FST files',sum(len(v) for v in out.values()),'bytes')
if __name__=='__main__':main()
