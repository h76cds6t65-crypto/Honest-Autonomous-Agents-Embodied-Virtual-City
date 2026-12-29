# SPDX-License-Identifier: LicenseRef-MITNC-1.0
import math
def protection(verdict,half_width):
    """Additional offline margin. Never relax a stop or generate a new proposal."""
    if (type(half_width) not in (float,int) or not math.isfinite(half_width)
            or half_width<0):raise ValueError('invalid uncertainty')
    if verdict['protect']:
        kind='fault' if verdict['over'] is None else 'over'
    elif abs(verdict['measured_gap'])+half_width>1:
        kind='uncertain'
    else:
        kind='within'
    return dict(kind=kind,protect=kind!='within',
                block_reuse=kind!='within' or verdict['block_reuse'],proposal=None)
