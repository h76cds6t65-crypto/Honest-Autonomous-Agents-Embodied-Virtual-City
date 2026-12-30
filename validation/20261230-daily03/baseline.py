# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Fixed report from a full five-day rerun. The pre-change module is archived separately."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trials import Study, BRANCH, CAT, advance, days, reports

with Study(':memory:',BRANCH,CAT) as db:
    scores=advance(db,list(days())[:481])
    events=reports(db.rows)
    print(json.dumps(dict(before=scores[469],after=scores[471],end=scores[479],
                 decisions=[events[i] for i in [470,474,476,478]],tip=db.tail),indent=2))
