#!/usr/bin/env python3
"""Extract only DATA.arc and native FST from the owned game image."""
import pathlib,argparse,subprocess
import funlabs as f
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--wbfs',type=pathlib.Path,default=pathlib.Path(r"E:\wbfs\Cabela's Survival - Shadows of Katmai [SAJP52]\SAJP52.wbfs"))
 p.add_argument('--kaynak',type=pathlib.Path,default=f.SOURCE);a=p.parse_args()
 dst=a.kaynak.resolve();assert dst.drive.upper()!='E:' and 'opencode' in [q.casefold() for q in dst.parts]
 wit=f.ROOT.parent/'araclar/wit/wit.exe'
 assert a.wbfs.is_file() and wit.is_file()
 subprocess.run([str(wit),'extract',str(a.wbfs),str(dst),'--overwrite','--files','+/files/Data/DATA.arc','--files','+/sys/fst.bin'],check=True)
 print('DATA.arc + FST extracted into temp.')

