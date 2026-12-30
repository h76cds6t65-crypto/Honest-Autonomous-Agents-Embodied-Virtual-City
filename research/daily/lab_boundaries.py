# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Single-host, synthetic rights, not a login system. No device or resident endpoint."""
from copy import deepcopy
from ledger import digest,Conflict
from room import require,integer,PEERS
from sequence import Trace
from focus import Focus


class Lineage(Trace):
    """An externally retained pin is required on recovery. Only one writer per file."""
    def __init__(self,path,identity,pin=None):
        super().__init__(path,identity,'study-lineage',1)
        try:
            current=self.pin()
            require(current==pin if pin is not None else current['count']==0,'untrusted head')
            self._tip=current
        except BaseException:
            self.close()
            raise

    def pin(self):
        count,head=self.j.verify(self.run)
        return dict(binding=self.run,count=count,tip=head)

    def commit(self,person,expected,snapshot,carrier):
        require(person==self.owner and expected==self._tip==self.pin(),'foreign or stale head')
        require(type(carrier) is str and carrier in ('fixture-1','fixture-2'),'unknown carrier')
        require(snapshot['owner']==person.resident and snapshot['origin']==person.run,'foreign sample')
        n=expected['count']
        if n:
            old=self.entries()[-1]
            require(old['through']<snapshot['through'],'not a later interval')
        self.append(n,dict(owner=person.resident,carrier=carrier,prior=expected['tip'],
                           through=snapshot['through'],evidence=digest(snapshot)))
        self._tip=self.pin()
        return self._tip.copy()


class Rooms:
    """Room visits give no authority to sample objects or private records."""
    def __init__(self):
        self.neighbours={p:tuple(q for q in PEERS if p!=q) for p in PEERS}
        self.visits={}
        self.rev=0
        self.changes=[]

    def edit(self,who,room,guest,op):
        require(room in PEERS and guest in self.neighbours[room],'unknown place')
        key=room,guest
        current=self.visits.get(key,{})
        require(op in ('offer','accept','leave','revoke','alone'),'operation')
        if op in ('offer','revoke','alone'):
            require(who==room,'only host')
        else:
            require(who==guest,'only guest')
        if op=='offer':
            require(not current,'open visit')
        elif op=='accept':
            require(current.get('phase')=='offer','no invitation')
        elif op!='alone':
            require(current,'no visit')
        self.rev+=1
        if op in ('offer','accept'):
            self.visits[key]=dict(phase=op,version=self.rev)
        elif op=='alone':
            self.visits={k:v for k,v in self.visits.items() if k[0]!=room}
        else:
            del self.visits[key]
        self.changes.append([self.rev,who,room,guest,op])

    def ticket(self,room,guest):
        v=self.visits.get((room,guest))
        return v['version'] if v and v['phase']=='accept' else None


class Window:
    """One scoped synthetic share. The raw reader is never called on an unresolved target."""
    def __init__(self,rooms,host,observer,items,*,grantor):
        require(host==grantor,'not shared by host')
        ticket=rooms.ticket(host,observer.resident)
        require(ticket is not None and items and set(items)<=set(('tile','book')),'no access')
        self.rooms,self.host,self.who,self.ticket=rooms,host,observer,ticket
        self.items=frozenset(items)
        self.focus=Focus(':memory:',observer,2)
        self.active=True

    def allowed(self):
        return self.active and self.rooms.ticket(self.host,self.who.resident)==self.ticket

    def revoke(self,who):
        require(who==self.host,'not host')
        self.active=False

    def look(self,who,key,t,targets,read,parent=None,visible=True):
        require(who==self.who,'wrong viewer')
        if not self.allowed():
            return 'forbidden'
        if not targets or len(targets)!=1:
            return 'ask'
        oid=targets[0]
        if oid not in self.items or visible is not True:
            return 'forbidden'
        return self.focus.receive(who,key,t,oid,permit=True,quality='clear',read=lambda:read(oid),
            parent=parent,mode='look_again' if parent else 'observe')

    def close(self):
        self.focus.close()


class Sources:
    """Append-only interpretations. Preserve the difference between evidence and conjecture."""
    def __init__(self,window):
        self.window=window
        self._versions=[]

    def record(self,who,kind,text,at,parents):
        require(who==self.window.who and self.window.allowed() and type(text) is str and text,'private authorship')
        require(kind in ('hypothesis','possible','fantasy','revision'),'derived only')
        require(integer(at,0,10**7) and parents and len(set(parents))==len(parents),'bad basis')
        items={v['id']:v for v in self.window.focus.entries() if v['state']=='noticed'}
        if self._versions:
            require(at>self._versions[-1]['at'],'backdating')
        require(all(k in items and items[k]['tick']<=at for k in parents),'no observation')
        if kind=='revision':
            require(self._versions and any(items[k]['tick']>self._versions[-1]['at']
                    and items[k]['parent'] in self._versions[-1]['basis'] for k in parents),'no fresh sample')
        v=dict(at=at,kind=kind,basis=list(parents),text=text,world_fact=False,
               prior=digest(self._versions[-1]) if self._versions else 'ROOT')
        self._versions.append(v)
        return deepcopy(v)

    def versions(self,who):
        require(who==self.window.who,'private')
        return deepcopy(self._versions)
