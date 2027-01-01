"""Local English extraction; never overwrite an existing translation table."""
import argparse,csv
from pathlib import Path
import yama_uret as native
def main():
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args()
 t=native.entries(native.LIST.read_bytes());blob=native.read_geom('i_text.edb',t);rows=native.source_rows(blob)
 with a.output.open('x',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['BOLUM','SIRA','HASH','EN','TR']);w.writerows((*r,'') for r in rows)
 print(len(rows),'English entries')
if __name__=='__main__':main()
