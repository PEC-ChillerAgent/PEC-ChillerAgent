"""Draw matched distillation effects and the stricter pass counts. Only the two panel files feed this figure."""
from pathlib import Path
import sys,csv,argparse
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
p=argparse.ArgumentParser()
p.add_argument('--audit',type=Path)
p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'figures')
args=p.parse_args()
D=Path(__file__).resolve().parent
def load(f):return list(csv.DictReader((D/f).open(encoding='utf-8-sig')))
arms=['KD','hardKD','pairKD','hardPairKD']
panels=['reference','transfer']
metrics=[]
for panel in panels:
 raw=load(panel+'/primary.csv')
 v=[next(t for t in raw if t['arm']==k and t['control']==k[:-2]+'CE')for k in arms]
 intervals=np.array([[float(x[a])for a in ['low','delta_pp','high']]for x in v])
 assert len(raw)==12 and all(float(x['holm'])>.05 for x in raw)
 assert all(-13<=lo<=pt<=hi<=13 for lo,pt,hi in intervals)
 metrics.append(intervals)
data=load('templates.csv')
raw=load('panels.csv')
show=['prior','hardCE','hardKD','teacher']
conditions=['amendment','fields','cycle','dual']
grid=np.array([[float(next(r['full']for r in data if r['panel']=='transfer'and r['language']=='zh'and r['block']==t and r['arm']==a and r['n']=='8')) for a in show] for t in conditions])
assert (grid>=0).all() and (grid<=8).all()
for i,a in enumerate(show):
 assert abs(grid[:,i].sum()-float(next(r['full']for r in raw if r['panel']=='transfer'and r['language']=='zh' and r['arm']==a)))<1e-7
out=args.out;out.mkdir(parents=True,exist_ok=True)
ink='#17324B';navy='#00468B';verm='#C94B12'
mpl.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],'pdf.fonttype':42,'svg.fonttype':'none','font.size':8,'axes.linewidth':.65,'axes.edgecolor':'#778B9B','text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'xtick.labelsize':7.5,'ytick.labelsize':7.6})
fig,axes=plt.subplots(1,2,figsize=(166/25.4,75/25.4),dpi=600)
fig.subplots_adjust(left=.119,right=.986,bottom=.219,top=.741,wspace=.463)
ax,b=axes
for j,(q,t)in enumerate(zip(axes,['Distillation effect','Five-request passes'])):
 q.text(-.273 if j==0 else -.365,1.343,'ab'[j],transform=q.transAxes,ha='left',va='center',weight='bold',fontsize=9.3)
 q.text(-.15 if j==0 else -.229,1.343,t,transform=q.transAxes,ha='left',va='center',weight='bold',fontsize=8.6)
 ax.spines[['top','right','left']].set_visible(False)
 q.tick_params(axis='y',length=0,pad=4)
ax.set_xlim(-13,13);ax.set_ylim(3.55,-.55);ax.set_yticks(range(4),['Standard','Hard cases','Bilingual','Both'])
ax.set_xticks([-12,-6,0,6,12]);ax.set_xlabel('KD minus CE (percentage points)',labelpad=4)
ax.axvline(0,lw=.95,color='#82919D',ls=(0,(3,2)),zorder=0)
ax.grid(axis='x',color='#DFE6EA',linewidth=.48,zorder=-1)
ax.tick_params(axis='x',length=2.5,pad=2.5)
for k,(v,marker,color,label)in enumerate(zip(metrics,['o','s'],[navy,verm],['Reference','Transfer'])):
 lo,c,hi=v.T
 ax.errorbar(c,np.arange(4)+(-.14 if k==0 else .14),xerr=np.array([c-lo,hi-c]),fmt=marker,color=color,ms=4.2,lw=1.1,capsize=2,mec='white',mew=.6,ecolor=color,label=label)
ax.legend(loc='lower center',bbox_to_anchor=(.46,1.041),ncol=2,frameon=False,fontsize=7.7,handlelength=1.45,columnspacing=1.25,handletextpad=.32,borderpad=.1)
cmap=LinearSegmentedColormap.from_list('counts',['#F2F6F8','#ADDADB','#388997','#00468B'])
b.imshow(grid,cmap=cmap,vmin=0,vmax=8,aspect='auto',interpolation='nearest')
b.spines[:].set_visible(False)
b.set_xticks(range(4),['Prior\n8B','Hard\nCE','Hard\nKD','Teacher\n14B'])
b.xaxis.tick_top();b.tick_params(axis='x',length=0,pad=3)
b.set_yticks(range(4),['Correction','Form fields','Prior cycle','Two sign-offs'])
for k in [.5,1.5,2.5]:
 b.axvline(k,color='white',lw=1.2)
 b.axhline(k,color='white',lw=1.2)
for (r,c),z in np.ndenumerate(grid):
 b.text(c,r,f'{z:.1f}',ha='center',va='center',fontsize=8.3,color='white' if z>=5.3 else '#102C3E',weight='bold')
b.set_xlabel('Transfer families passing (out of 8)',labelpad=14)
fig.canvas.draw()
if args.audit:
 sys.path.insert(0,str(args.audit))
 from audit_panel_alignment import require_matplotlib_panel_alignment
 require_matplotlib_panel_alignment(fig,panel_ids=['a','b'],row_groups=[['a','b']],json_out=out/'Fig10.alignment.json',tolerance_pt=1.5,gutter_tolerance_pt=1.5,strict=True)
fig.savefig(out/'Fig10.pdf',format='pdf',dpi=600,facecolor='white')
fig.savefig(out/'Fig10.svg',format='svg',dpi=600,facecolor='white')
fig.savefig(out/'Fig10.tiff',format='tiff',dpi=600,pil_kwargs={'compression':'tiff_lzw'},facecolor='white')
fig.savefig(out/'Fig10.png',format='png',dpi=600,facecolor='white')
