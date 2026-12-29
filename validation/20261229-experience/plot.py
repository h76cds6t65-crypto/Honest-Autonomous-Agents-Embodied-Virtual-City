# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Optional chart. Matplotlib with Noto Sans CJK."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
here=Path(__file__).resolve().parent
doc=json.loads((here/'results.json').read_bytes())
f=json.loads((here/'fixed.json').read_bytes())
plt.rcParams.update({'font.family':['Noto Sans CJK JP','DejaVu Sans'],'font.size':12})
ink='#192B47'
blue='#007F79'
purple='#7964B3'
grey='#bac9d9'
fig,ax=plt.subplots(1,2,figsize=(11.8,5.4),dpi=150)
fig.subplots_adjust(left=.075,right=.97,bottom=.23,top=.68,wspace=.20)
fig.text(.045,.898,'練習之後，兩根手指的力道更接近了嗎？',size=20,color=ink,weight='bold')
fig.text(.046,.818,'M 型局部雙指試台   /   法向力差絕對值（微牛頓），越低越平衡   /   兩圖使用相同刻度',size=12,color=ink)
for axis,group,label in zip(ax,['same','transfer'],['原材料','更換材料']):
    a=f['groups'][group]['pairs']
    a=[r for r in a if round(r['total_mm']*1000)in(54,64,71)]
    assert len(a)==3
    g=doc['press']['held'if group=='same'else 'transfer']['trials']
    fixed=[abs(x['actual_uN'][0]-x['actual_uN'][1])for x in g if x['mode']=='fixed']
    axis.set_axisbelow(True)
    axis.grid(axis='y',color='#e6ebf1')
    for n,(color,ys) in enumerate([(grey,fixed),(purple,[r['frozen_uN']for r in a]),(blue,[r['fitted_uN']for r in a])]):
        axis.bar([i+.245*(n-1)for i in range(3)],ys,.21,color=color)
        if n==2:
            for i,y in enumerate(ys):axis.text(i+.245,y+.10,f'{y:.2f}',ha='center',size=10,color=color)
    axis.set_title(label,loc='left',color=ink,size=15,weight='bold',pad=10)
    axis.set_xticks([0,1,2],['54 µm','64 µm','71 µm'])
    axis.set_yticks(range(6))
    axis.set_ylim(0,5)
    axis.tick_params(length=0,pad=6,colors=ink)
    for z in axis.spines.values():z.set_visible(False)
fig.legend(handles=[Patch(color=c,label=l)for c,l in [(grey,'固定 60%'),(purple,'練習後固定 60.9%（追加）'),(blue,'按行程重新計算')]],
    ncol=3,loc='lower left',bbox_to_anchor=(.045,.063),frameon=False,labelcolor=ink)
fig.text(.047,.025,'橫軸為雙指總行程。百分比為分給食指的行程。每個點來自一個確定性模擬條件。',size=10,color='#4d6075')
fig.savefig(here/'force.png',facecolor='white')
