# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Aggregate publication chart. Use the two public summary files."""
import json,sys
from pathlib import Path
from verify import verify
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
p=Path(__file__).resolve().parent
d,x=[json.loads((p/f).read_text()) for f in ('results.json','stress.json')]
s=d['scores'];v=verify(d,x)
fg='#19263c';muted='#495c71';a='#7560a8';b='#00796e';orange='#af4a21'
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig=plt.figure(figsize=(9.4,7.6),dpi=145,facecolor='white')
def text(x,y,t,sz,c=fg,**kw):fig.text(x,y,t,fontproperties=font,fontsize=sz,color=c,**kw)
text(.063,.932,'觸覺 06    /    食指與中指的導軌試驗',12,muted)
text(.063,.865,'加力時機能減少滑移，判讀能力仍待驗證',22)
text(.063,.816,'雙指平均累積滑移（微米）    ·    相同加力脈衝    ·    數值越小越好',12,muted)
ax=fig.add_axes([.197,.338,.694,.403])
for i,(key,n) in enumerate(zip(('early','late','pull','reverse','low'),('提前受拉','延後受拉','正向受拉','反向受拉','低摩擦'))):
    l,r=[s[key+'_'+m]['full_mm']*1000 for m in ('timed','fusion')]
    y=4-i
    ax.plot([0,24],[y,y],color='#e5eaf0',lw=.9)
    ax.plot([l,r],[y+.08,y-.08],color='#c9cfdb',lw=2)
    ax.scatter([l,r],[y+.08,y-.08],s=86,c=[a,b],zorder=3)
    ax.text(-1.05,y,n,ha='right',va='center',fontproperties=font,fontsize=12,color=fg)
    ax.text(l+.46,y+.12,f'{l:.2f}',fontsize=11,va='center',color=a)
    ax.text(r-.46,y-.12,f'{r:.2f}',fontsize=11,ha='right',va='center',color=b)
ax.set(xlim=(0,25.5),ylim=(-.45,4.55),yticks=[],xticks=[0,5,10,15,20,25])
ax.tick_params(length=0,colors=muted,pad=6)
for border in ax.spines.values():border.set_visible(False)
for i,(lab,col) in enumerate([('預定時間加力',a),('感測後加力',b)]):
    text(.197+.198*i,.754,'●  '+lab,12,col)
fig.add_artist(Line2D([.063,.94],[.274,.274],color='#d9e0ea',lw=1))
drop=100*(1-v['mean_slip_mm']['fusion']/v['mean_slip_mm']['timed'])
text(.063,.203,'一般摩擦四例平均少 %.1f%%'%drop,16,b)
text(.55,.203,'低摩擦時略有退步',16,orange)
text(.063,.147,'一般摩擦及靜止的 200 個判讀時窗中，只有 1 個屬於明確滑動，新舊方法都判對。',12,fg)
text(.063,.088,'零摩擦另列於報告。微型試台由導軌承重，尚未驗證自由杯抓握。',11,muted)
fig.savefig(sys.argv[1])
