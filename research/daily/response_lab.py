# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""One finite, scoped invitation in a synthetic fixture. No messaging transport."""
from dataclasses import dataclass
from ledger import digest


@dataclass(frozen=True)
class Reply:
    thread: str
    author: str
    to: str
    at: int
    kind: str


class Invitation:
    """The receiver gets explicit messages and its scheduler's slot status only."""
    def __init__(self,run,book,revision,at):
        self.id=digest([run,'A','B',book,revision,at,'link03'])
        self.at=at
        self.status='unanswered'
        self.history=[]

    def receive(self,msg,now):
        if (type(msg) is not Reply or msg.thread!=self.id or msg.to!='A'
                or type(msg.at) is not int or type(now) is not int or msg.at!=now
                or type(msg.kind) is not str or self.status in ('declined','withdrawn','used')):
            return False
        if self.history and now<=self.history[-1]['at']:return False
        if msg.author=='scheduler' and now==self.at and msg.kind=='no_slot':
            self.status='no_slot'
        elif msg.author!='B':
            return False
        elif msg.kind in ('declined','busy','withdrawn') and now==self.at:
            self.status=msg.kind
        elif (self.status in ('busy','no_slot') and now==self.at+1 and msg.kind=='new_offer'):
            # One new opportunity, never an authorization to see or to move.
            self.status='used'
        else:
            return False
        self.history.append(vars(msg).copy())
        return True

