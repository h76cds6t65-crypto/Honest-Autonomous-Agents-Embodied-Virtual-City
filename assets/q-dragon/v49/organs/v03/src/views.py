"""Extract the real v03 assembly in Blender, then render the eight-view atlas in regular Python."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'v02/src'))
if __name__=='__main__':
    mode,cache=sys.argv[-2:];cache=Path(cache)
    if mode=='extract':
        from atlas_extract import run
        run(cache,ROOT/'systems/Q_Organ_Systems_v03.blend')
    elif mode=='render':
        from multiview import main
        main(cache,ROOT)
    else:raise ValueError(mode)
