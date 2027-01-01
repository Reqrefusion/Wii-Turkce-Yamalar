#!/usr/bin/env python3
"""Only extract the files used by the Rampage native translation/validator."""
import argparse,pathlib,subprocess
import pipeworks
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--wbfs',type=pathlib.Path,default=pathlib.Path(r'E:\wbfs\Rampage - Total Destruction [RPGE5D]\RPGE5D.wbfs'))
 ap.add_argument('--kaynak',type=pathlib.Path,default=pipeworks.SOURCE)
 a=ap.parse_args()
 wit=pipeworks.ROOT.parent/'araclar/wit/wit.exe'
 assert a.wbfs.is_file() and wit.is_file()
 dest=a.kaynak.resolve()
 assert 'opencode' in [x.casefold() for x in dest.parts] and dest.drive.upper()!='E:'
 selection=sorted(set(pipeworks.TEXT_FILES)|set(pipeworks.FONTS)|{'homebutton/home.csv','homebutton/home_nosave.csv','homebutton/homeBtn_ENG.arc'})
 cmd=[str(wit),'extract',str(a.wbfs),str(dest),'--overwrite']
 for f in selection:cmd+=['--files','+/files/'+f]
 cmd+=['--files','+/sys/fst.bin']
 subprocess.run(cmd,check=True)
 print('Extraction complete:',len(selection),'game resources + FST')
if __name__=='__main__':main()

