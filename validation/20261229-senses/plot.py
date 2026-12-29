# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Redraw two axes from the public decimated series. No private files."""
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from pathlib import Path
import json,sys
here=Path(__file__).parent
live=json.loads((here/'results.json').read_text())['live']
font=FontProperties(fname=sys.argv[1] if len(sys.argv)>1 else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
dark='#192D42';gray='#415A6C'
fig,axs=plt.subplots(2,1,figsize=(10,7.4),dpi=140,sharex=True)
fig.subplots_adjust(left=.092,right=.875,top=.76,bottom=.16,hspace=.37)
def text(x,y,s,c,size):
    fig.text(x,y,s,fontproperties=font,color=c,fontsize=size)
text(.06,.944,'星庭    /    共用感覺框架 01                                     M 型雙指   ·   480 Hz   ·   離線模擬',gray,11)
text(.06,.868,'相同拉力下，訊號矛盾時停止加力',dark,22)
settings=[('conflict','#B54422','位置矛盾','-'),('normal','#006F72','感測正常','-'),('loss300','#6743A7','中途斷訊','--')]
for i,ax in enumerate(axs):
    for side,sp in ax.spines.items():sp.set_visible(False)
    ax.grid(axis='y',lw=.7,color='#D8E1E8')
    ax.tick_params(axis='both',length=0,labelsize=10,colors=gray,pad=7)
    ax.set_xlim(240,384);ax.set_xticks([240,264,288,300,324,348,372])
    ax.set_ylim(*[(10,23),(-2,49)][i])
    ax.set_yticks([[10,13,16,19,22],[0,10,20,30,40]][i])
    ax.set_title(['兩指平均法向反力（µN）','滑塊相對起點的位置（µm）'][i],fontproperties=font,color=dark,fontsize=13,loc='left',pad=12)
    for n,c,title in ((264,settings[0][1],'264  判斷分岔'),(300,settings[2][1],'300  斷訊')):
        ax.axvline(n,c=c,alpha=.62,lw=1,ls=':')
        if not i:ax.text(n+2,21.9 if n==264 else 21.9,title,color=c,fontproperties=font,fontsize=10)
    for key,c,name,style in settings:
        data=live[key]['curve']
        if key=='loss300':data=[r for r in data if r[0]>=300]
        x=[r[0]for r in data];y=[r[i+1] for r in data]
        ax.plot(x,y,color=c,lw=2.5,ls=style)
        ax.text(386,y[-1],name,color=c,fontproperties=font,fontsize=11,va='center')
        ax.scatter(x[-1],y[-1],s=26,color=c,zorder=4,clip_on=False)
axs[1].set_xlabel('控制步（從 0 起算）',fontproperties=font,color=gray,fontsize=11,labelpad=8)
text(.06,.038,'顯示第 240 至 384 步，每兩步取一點。斷訊組在第 300 步前與正常組重疊。滑塊位移與指腹滑移分開計算。',gray,10)
fig.savefig(here/'response.png')
