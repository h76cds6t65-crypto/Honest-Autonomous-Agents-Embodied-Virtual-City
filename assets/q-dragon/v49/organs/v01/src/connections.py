"""Named, directed interfaces. Each line describes the source and destination of a physical or signal flow."""
from collections import defaultdict
EDGES=[]
def edges(domain,chains):
    for line in chains.split(';'):
        chain=line.strip().split()
        for a,b in zip(chain,chain[1:]):
            if (domain,a,b) not in EDGES:EDGES.append((domain,a,b))
edges('blood','B02 A01 B04 B05 A02 B07 A01 B01 B10 B03 A01; B04 B06 A03 B08 A01; B01 B09 A01; B01 C01 B03; B01 C02 B03; B01 E09 B03; H01 B11 E09; E02 B11; E03 B11')
edges('air','ENV_AIR G06 D08 G01 A05 A06 A02; ENV_AIR G07 D08; A05 A07 A03')
edges('mechanics','H07 H06 A04 A09 A02; A04 A10 A03; H08 H06; H06 A08 A01; J03 J01 H06; J04 J02 H06; J05 H06; H09 E02; H09 E03; H06 J07; H06 J08')
edges('urine','C01 C03 C05 C06 EXTERIOR; C02 C04 C05')
edges('food','INTAKE D01 D08 D09 D10 E01 E02 E03 E04 E06 E07 E08 EXTERIOR; E04 E05')
edges('saliva','D02 D01; D03 D01; D04 D01; D05 D01; D06 D01; D07 D01')
edges('bile','E09 E12 E10; E10 E12 E01; E03 B11')
edges('juice','E11 E13 E01')
edges('lymph','E02 H04 H03 H04 B02; B10 H04')
edges('hormone','E11 E09; F01 F04 F11 F01; F04 F12 F01; F01 F05 F01; F04 F06 F01; F07 C01; F08 C01; F09 C02; F10 C02; C01 H05; C02 H05; R01 F01; R02 F01')
edges('nerve','G02 F01; G03 F01; G10 G04 F01; G11 G05 F01; G06 F01; G07 F01; F01 F03 A01; F03 D10; F03 G09; G08 F02 F01; J01 F02; J02 F02; J05 F02; C05 F03; F03 C05; F01 G01')
edges('heat_water','B10 G08 G09 EXTERIOR; G09 G08')
edges('cell','H05 B10 H01; H02 H03')
edges('mana','ENV_MANA J06 MAG_OUTPUT')
edges('geometry','R01 R03 R05 R06; R02 R04 R05; R05 C05; R05 E07; R06 C06; R06 E07; J07 G08; J08 G08')
EXTERNAL={'ENV_AIR':(0,-.18,.65),'INTAKE':(0,-.17,.616),'EXTERIOR':(0,-.03,.247),'ENV_MANA':(.12,.21,.28),'MAG_OUTPUT':(.13,.20,.25)}
def port_list(k,metas):
    import numpy as np
    def ctr(i):return np.array(metas[i]['origin'] if i in metas else EXTERNAL[i])
    out=[]
    for domain,a,b in EDGES:
        if k not in (a,b):continue
        peer=b if k==a else a;direct='out' if k==a else 'in'
        center=ctr(k);other=ctr(peer);direction=other-center
        half=np.ptp(metas[k]['bounds_m'],axis=0)*.5
        end=center+direction/max(np.linalg.norm(direction/np.maximum(half,1e-7)),1e-8)*.85 if np.linalg.norm(direction)>1e-9 else center
        named=metas[k].get('port_landmarks',{});key=domain+'_'+direct+'_'+peer
        if key in named:end=np.array(named[key])
        out.append(dict(id=key,domain=domain,peer=peer,direction=direct,edge=domain+'_'+a+'_'+b,point_m=end.tolist(),axis=(direction/(np.linalg.norm(direction) or 1)).tolist()))
    return out
