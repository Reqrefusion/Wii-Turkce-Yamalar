from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R2TP41/kaynak'
ISO=Path('E:/wbfs/TMNT - Smash-Up Cowabunga! [R2TP41]/R2TP41.wbfs')
WIT=ROOT.parent/'araclar/wit/wit.exe'
if __name__=='__main__':
 subprocess.run([str(WIT),'extract',str(ISO),str(SOURCE),'--overwrite','--files','+/files/COMMON.PAC','--files','+/sys/main.dol','--files','+/sys/fst.bin','--files','+/files/menu/0/HBM.arc','--files','+/files/menu/1/HBM.arc'],check=True)
 subprocess.run([str(WIT),'extract',str(ISO),'--dest',str(SOURCE.parent/'strap'),'--overwrite','--psel','DATA','--files','+*menu/0/STRAP.PAC','--files','+*menu/1/STRAP.PAC'],check=True)

 # Only the seven English title packages and their byte-identical region copies.
 args=[str(WIT),'extract',str(ISO),'--dest',str(SOURCE.parent/'ui_1230'),'--overwrite','--psel','DATA']
 for pac in ('EXTRA.PAC', 'MAINMENU.PAC', 'MISSION.PAC', 'OPTION.PAC', 'RESULT_MIS.PAC', 'RULE.PAC', 'STAGE.PAC'):
  for i in (0,1):args+=['--files',f'+*menu/{i}/{pac}']
 subprocess.run(args,check=True)

 # Additional verified titles; only English 0/1 PAC pairs, no other assets.
 args=[str(WIT),'extract',str(ISO),'--dest',str(SOURCE.parent/'ui_second'),'--overwrite','--psel','DATA']
 for pac in ('BONUS.PAC', 'COLLECTION2D.PAC', 'CSEL.PAC', 'CUP.PAC', 'CUPRESULT.PAC', 'CUPSELECT.PAC', 'CUPVIEW.PAC', 'HOT.PAC', 'LOBBY.PAC', 'RESULT_BON.PAC', 'RESULT_BR.PAC', 'RESULT_STR.PAC', 'RESULT_SUR.PAC', 'TOURNAMENT.PAC', 'WIN_ENT.PAC', 'WIN_NXT.PAC', 'WIN_SEL.PAC'):
  for i in (0,1):args+=['--files',f'+*menu/{i}/{pac}']
 subprocess.run(args,check=True)

 # Verified identical STAGE0 menu title in both English copies; no other archives needed.
 args=[str(WIT),'extract',str(ISO),'--dest',str(SOURCE.parent/'ui_third'),'--overwrite','--psel','DATA']
 for i in (0,1):args+=['--files',f'+*menu/{i}/STAGE0.PAC']
 subprocess.run(args,check=True)
