# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""A repeating three-state contact strip on the fixed shelf. Simulated, not hardware."""
from dataclasses import dataclass
from room import DT,integer
from travel_check import PITCH


@dataclass(frozen=True)
class Mark:
    run:str
    seat:str
    book:str
    revision:int
    at:int
    band:int
    source:str='shelf-strip'


def stripe(mm):
    return (mm//PITCH)%3


def acquire(scene,run,seat,book,at,*,granted,paid,offset=0):
    """Examiner only. Encode the current contact into three symbols, without a goal."""
    if (granted is not True or paid is not True or scene['steps']*DT!=at
            or type(offset) is not int or book not in scene['books']):return None
    obj=scene['books'][book]
    return Mark(run,seat,book,obj['revision'],at,stripe(obj['position_mm']+offset))


def guard(ctx,eye,mark,prior,*,clock,independent,paid,granted):
    # This is veto-only. Neither an observation nor a correction can originate here.
    if prior[0] is None:return prior
    if independent is not True or paid is not True or granted is not True:
        return None,'path_unknown'
    if (type(mark) is not Mark or type(mark.at) is not int or type(clock) is not int
            or type(mark.revision) is not int or not integer(mark.band,0,2)
            or mark.at!=clock or clock!=(ctx.window+2)*DT
            or (mark.run,mark.seat,mark.book,mark.revision,mark.source)!=
               (ctx.run,ctx.viewer,ctx.book,ctx.version,'shelf-strip')):
        return None,'wrong_strip'
    if not integer(eye,0,500) or stripe(eye)!=mark.band:
        return None,'strip_disagrees'
    return prior

