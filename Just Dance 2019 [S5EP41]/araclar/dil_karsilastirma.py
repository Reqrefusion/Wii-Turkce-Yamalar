from pathlib import Path
import sys,subprocess
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/"araclar"))
from ubiart_loc8_kaynak import main
if __name__=="__main__":
    if "--extract" in sys.argv:
        sys.argv.remove("--extract")
        wit=ROOT.parent/"araclar/wit/wit.exe"
        source=Path(r"E:\wbfs\Just Dance 2019 [S5EP41]\S5EP41.wbfs")
        dest=Path.home()/"AppData/Local/Temp/opencode/wii/S5EP41/kaynak/DATA"
        subprocess.run([str(wit),"extract",str(source),"--dest",str(dest),"--overwrite","--psel","DATA","--files","+/files/bundlelogic_wii.ipk","--files","+/files/bundle_wii.ipk"],check=True)
    main(ROOT,"S5EP41")