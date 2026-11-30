from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root.parent/'v03/src'))
import body_retest
body_retest.ROOT=root
if __name__=='__main__':body_retest.run()
