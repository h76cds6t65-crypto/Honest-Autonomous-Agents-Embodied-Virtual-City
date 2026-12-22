# SPDX-License-Identifier: LicenseRef-MITNC-1.0
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import preview
for az in (0,45,90,-45,-90):preview('rend/V14_'+str(az)+'.png','V14',az)
