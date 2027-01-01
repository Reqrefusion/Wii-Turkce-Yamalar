from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/"araclar"))
from ubiart_loc8_kaynak import main
if __name__=="__main__":main(ROOT,"SE3P41")
