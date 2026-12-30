# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""One-shot, authorized simulated disclosure. No ambient or private-memory access."""
from streams import Identity
from lab_boundaries import Rooms,Window
from room import require
from ledger import digest


def visit(run,t,book,phase,acquire,mode='share'):
    require(mode in ('share','decline','unshared','withdraw','leave','no_slot','blocked','late_revoke'),'visit')
    if mode=='no_slot' or phase!='awake':
        return None
    rooms=Rooms()
    rooms.edit('A','A','B','offer')
    if mode=='decline':
        return None
    rooms.edit('B','A','B','accept')
    observer=Identity(run,'B','M','guest-study','1')
    items=['book'] if mode!='unshared' else ['tile']
    w=Window(rooms,'A',observer,items,grantor='A')
    k=digest([run,t,book,'B'])
    try:
        if mode=='withdraw':
            rooms.edit('A','A','B','revoke')
        if mode=='leave':
            rooms.edit('B','A','B','leave')
        def read(which):
            require(which=='book','scope')
            return acquire()
        state=w.look(observer,k,t,['book'],read,visible=mode!='blocked')
        if state!='noticed':
            return None
        if mode=='late_revoke':
            w.revoke('A')
        if not w.allowed():
            return None
        require(w.look(observer,k,t,['book'],read)=='duplicate','retry')
        value=w.focus.entries()[0]['value']
        # Derive separate views. The public observation is bound to the event,
        # without disclosing the participant's goal, feeling, or action history.
        return dict(run=run,at=t,from_seat='B',to_seat='A',book=book,reading=value,
                    ticket=w.ticket,event=k,path='guest_scale')
    finally:
        w.close()


def combine(ctx,a,witness,now,*,valid):
    """A mismatch is evidence of conflict. Neither party is automatically correct."""
    if a['control']=='defer':
        return a['reason'],None
    if not valid or witness is None:
        return 'no_authorized_check',None
    w=witness
    if (a['scope']!=digest(vars(ctx)) or ctx.viewer!='A' or now!=ctx.window+1
            or w['run']!=ctx.run or w['from_seat']!='B' or w['to_seat']!='A'
            or w['book']!=ctx.book or w['at']!=now or w['path']!='guest_scale'
            or w['event']!=digest([ctx.run,now,ctx.book,'B'])):
        return 'unusable_check',None
    v=w['reading']
    if (type(v['mm']) is not int or type(v['revision']) is not int
            or v['revision']!=ctx.version or v['unit']!='mm' or v['revision']<1):
        return 'wrong_version_or_units',None
    if v['mm']!=a['position_mm']:
        return 'conflict',None
    return 'consistent',a['offer_mm']
