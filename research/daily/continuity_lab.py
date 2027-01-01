# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Scoped continuity checks for the anonymous link_01 experiment. No live actor."""
from copy import deepcopy
from ledger import digest
from room import require


def remember(x,book):
    # Keep the actual originating entry. The latest note may be unrelated after sleep.
    ep=x['episode']
    when=ep['when']
    n=x['scene']['inner']['A']
    note=deepcopy(n['note'])
    event=x['ledger'][when]['read']
    require(ep['book']==book and ep['trace']==note['version'] and note['at']==when
            and note['owner']==ep['owner']=='A' and ep['origin']==note['kind']=='observed'
            and note['source']==when-1 and x['ledger'][when-1]['moved']
            and note['reading']['object']==book and note['reading']['mm']==event['mm']
            and note['reading']['delta']+event['mm']==ep['target']==x['goal']
            and ep['shared_event']==event['event'] and ep['revision']==event['revision'],'origin')
    raw=dict(run=x['seed'],form='M',entry=note,episode=deepcopy(ep),observation=deepcopy(event))
    return dict(raw=raw,tip=digest(raw))


def usable(x,seal,book,t):
    # Integrity relies on the separately retained checkpoint. It does not authenticate a writer.
    if not seal or not x['episode'] or seal['tip']!=digest(seal['raw']):
        return False
    raw=seal['raw']
    ep=raw['episode']
    i=ep['when']
    return (raw['run']==x['seed'] and raw['form']=='M' and ep==x['episode']
            and ep['book']==book and ep['target']==x['goal'] and 0<=i<t==len(x['ledger'])
            and raw['observation']==x['ledger'][i]['read']
            and x['scene']['books'][book]['revision']==ep['revision'])


def stop(x,owner,version,t):
    # A scoped experimental withdrawal supplied by the owner. Do not count a miss as withdrawal.
    if owner!='A' or x['scene']['steps']!=t or not x.get('episode'):
        return False
    n=x['scene']['inner'][owner]
    track=n['tracks']['other']
    if not n['request'] or type(version) is not int or version!=track['version']:
        return False
    n['request']=None
    track.update(state='dropped',version=version+1,used=t)
    x['pending']=None
    return True

