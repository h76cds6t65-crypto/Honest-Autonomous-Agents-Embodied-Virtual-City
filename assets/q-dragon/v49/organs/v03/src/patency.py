"""Measure actual positive-volume overlap of successive lumen domains on a local millimetre grid."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt,label
from volumes import mask
ROOT=Path(__file__).resolve().parents[1]
POSES=('rest','sit','knee_bend_120')
UR1='C03|Inner_left ureter_FJ3144';UR2='C04|Inner_right ureter_FJ3146'
BLAD='C05|Inner_urinary bladder_FJ3149';URETH='C06|Urethral_lumen'
STOM='D10|Inner_stomach_FJ2564';DUOD='E01|Inner_duodenum_FJ2573'
CEC='E04|Inner_cecum_FJ2599';APP='E05|Inner_appendix_FJ2565';RECT='E07|Inner_rectum_FJ2571';ANAL='E08|Anal_canal_fluid_domain'
GB='E10|Inner_gallbladder_FJ2817';NECK='E10|Lumen_Gallbladder_neck_outlet';CYST='E12|Lumen_cystic duct_FJ3080';CBD='E12|Lumen_Common_bile_duct_to_duodenum';CHD='E12|Lumen_common hepatic duct_FJ3079'
PD='E13|Inner_pancreatic duct_FJ1896'
J,I,C=('E02|Continuous_lumen_E02','E03|Continuous_lumen_E03','E06|Continuous_lumen_E06')
CASES={
 'C01-C03':['C01|Lumen_Renal_pelvis_to_ureter',UR1],
 'C02-C04':['C02|Lumen_Renal_pelvis_to_ureter',UR2],
 'C03-C05':[UR1,BLAD],'C04-C05':[UR2,BLAD],'C05-C06':[URETH,BLAD],
 'D10-E01':[STOM,'D10|Pyloroduodenal_junction:bore',DUOD],
 'E01-E02':[DUOD,J],'E02-E03':[J,'E02|Jejunoileal_junction:bore',I],
 'E03-E04':[I,'E03|Ileocecal_junction:bore',CEC],'E04-E05':[CEC,APP],'E04-E06':[CEC,C],
 'E06-E07':[C,RECT],'E07-E08':[RECT,'E07|Anorectal_junction:bore',ANAL],
 'E01-E12':[CBD,DUOD],'E01-E13':[PD,DUOD],'E10-E12':[GB,NECK,CYST],
 'E12-cystic-common':[CYST,CBD],'E12-hepatic-common':[CHD,CBD]}
SIDE_POINTS={'C01-C03':'end','C02-C04':'end','E01-E12':'end','E01-E13':'start'}
def write(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
def read(path):return json.loads(path.read_text())
def capped(rings):
    a,b,_=rings.shape;idx=np.arange((a-1)*b).reshape(a-1,b)
    right=np.roll(idx,-1,axis=1)
    f=np.vstack((np.stack([idx,right,right+b],-1).reshape(-1,3),np.stack([idx,right+b,idx+b],-1).reshape(-1,3)))
    j=np.arange(b);n=np.roll(j,-1);q=b*(a-1);c=b*a
    f=np.vstack([f,np.stack([j*0+c,n,j],-1),np.stack([j*0+c+1,q+j,q+n],-1)])
    return np.vstack([rings.reshape(-1,3),rings[0].mean(0),rings[-1].mean(0)]),f
class Geometry:
    def __init__(self,cache,pose,frame):
        self.pose=pose
        self.coords=np.load(cache/f'{pose}_{frame}.npz')
        self.faces=np.load(cache/'faces.npz')
        self.meta=read(cache/'index.json');self.cache={}
    def get(self,n):
        if n not in self.cache:
            if n.endswith(':bore'):
                key=n[:-5];v=self.coords[key];ans=capped(v[len(v)//2:].astype(float).reshape(-1,28,3))
            else:
                assert self.meta[n]['closed'],n
                ans=self.coords[n].astype(float),self.faces[n]
            self.cache[n]=ans
        return self.cache[n]
    def center(self,pair,n1,n2,record):
        if pair=='E01-E02':
            from junction_window import ANCHORS
            return np.asarray(ANCHORS[self.pose])
        for n in (n1,n2):
            if n.endswith(':bore') or 'Measured_bridge_' in n:
                v,_=self.get(n)
                first=CASES[pair].index(n)==1 and n2==n
                return v[-2 if first else -1]
        if pair in SIDE_POINTS:
            v,_=self.get(n1);return v[-1 if SIDE_POINTS[pair]=='end' else -2]
        if pair in ('C03-C05','C04-C05'):
            k=n1.split('|')[0];native=next(n for n,r in self.meta.items() if r['component']==k and 'tip' in r);return self.coords[n1][self.meta[native]['tip']].mean(0)
        if pair=='C05-C06':
            return self.coords[URETH][self.meta[URETH]['tip']].mean(0)
        if pair=='E10-E12':
            return self.get(NECK)[0][-2 if n2==NECK else -1]
        if pair.startswith('E12-'):return self.get(CBD)[0][-2]
        return np.mean(record[pair]['affected_triangle_bbox_mm'],axis=0)
def overlap(g,pair,n1,n2,rec,h,half=3.4):
    center=g.center(pair,n1,n2,rec);side=2*int(np.ceil(half/h))+1;shape=(side,side,side);origin=center-((side-1)/2)*h
    a=mask(*g.get(n1),origin,shape,h);b=mask(*g.get(n2),origin,shape,h)
    match=a&b;labels,count=label(match)
    largest=np.bincount(labels.ravel())[1:].max(initial=0)
    pad=np.pad(match,1);inside=distance_transform_edt(pad)[1:-1,1:-1,1:-1]*h
    return dict(a=n1,b=n2,center_mm=center.tolist(),pitch_mm=h,shared_voxels=int(match.sum()),
             largest_connected_overlap_mm3=float(largest*h**3),max_overlap_inscribed_sample_mm=float(inside.max()),seeds_in_window=[int(a.sum()),int(b.sum())])
def run(cache,stage):
    contacts=read(ROOT/'qa/after/contacts.json');results={};fail=[]
    for pose in POSES:
        for frame in (1,13):
            state=pose+'_'+str(frame);g=Geometry(cache,pose,frame);out={}
            for pair,parts in CASES.items():
                rec=contacts[pose][str(frame)];out[pair]=[]
                for n1,n2 in zip(parts,parts[1:]):
                    tests=[overlap(g,pair,n1,n2,rec,h) for h in (.16,.10)]
                    if min(t['largest_connected_overlap_mm3']/t['pitch_mm']**3 for t in tests)<2.999:fail.append((state,pair,n1,n2,tests[-1]['largest_connected_overlap_mm3']))
                    out[pair].append(tests)
            results[state]=out
    write(ROOT/'qa'/stage/'lumen_overlaps.json',{'states':results,'below_three_connected_voxel_screen':fail})
    print('LUMEN RESULTS',len(CASES),'cases',len(fail),'weak',flush=True);print(*fail,sep='\n',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('stage');args=p.parse_args();run(args.cache,args.stage)
