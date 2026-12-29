"""Figure 9. Optional --audit DIR accepts the local editorial QA utilities."""
import csv,sys,argparse,subprocess
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
p=argparse.ArgumentParser()
p.add_argument('--audit',type=Path);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'figures')
args=p.parse_args()
out=args.out;out.mkdir(exist_ok=True,parents=True)
with (Path(__file__).resolve().parent/'derived/paired_diagnostics.csv').open(encoding='utf8')as s:
 data={(r['lang'],r['control'],r['metric']):tuple(float(r[k])for k in ('delta_pp','lo95','hi95'))for r in csv.DictReader(s)if r['model']=='CE'}
assert len(data)==20 and all(-42<=l<=m<=h<=90 for m,l,h in data.values())
mpl.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],'pdf.fonttype':42,'svg.fonttype':'none','font.size':8.0,'axes.linewidth':.65,'axes.edgecolor':'#768A9D','xtick.color':'#344962','ytick.color':'#243953','text.color':'#182F4A','axes.labelcolor':'#243953','xtick.labelsize':7.4,'ytick.labelsize':7.8})
fig,ax=plt.subplots(1,2,figsize=(166/25.4,79/25.4),dpi=150,sharey=True)
fig.subplots_adjust(left=.208,right=.986,top=.755,bottom=.206,wspace=.115)
arms=['boundRule','charLR','probeLR','prior','teacher']
labs=['Event matching','Character classifier','Frozen 8B features','8B, prior adapter','14B teacher']
pal=['#135796','#B74B15']
for j,(a,lang,name)in enumerate(zip(ax,['zh','en'],['Chinese inputs','English inputs'])):
 a.set_xlim(-42,90); a.set_ylim(-.48,4.48);a.set_yticks(range(5),labs[::-1])
 a.spines[['left','right','top']].set_visible(False)
 a.tick_params(axis='y',length=0,pad=6);a.tick_params(axis='x',length=2.9,pad=3)
 a.set_xticks([-40,-20,0,20,40,60,80]);a.grid(axis='x',color='#DDE5EB',lw=.44,zorder=0)
 a.axvline(0,color='#485C6A',lw=.86,zorder=2,ls=(0,(2.3,1.8)))
 for pos,key in enumerate(arms):
  for ii,(met,mk,dy)in enumerate([('both','o',.145),('full','s',-.145)]):
   m,l,h=data[lang,key,met]
   a.errorbar(m,4-pos+dy,xerr=[[m-l],[h-m]],fmt=mk,color=pal[ii],ecolor=pal[ii],ms=4.6,markeredgecolor='white',markeredgewidth=.45,capsize=2.25,elinewidth=1.1,zorder=4)
 a.text(.0,1.068,'ab'[j],fontsize=10.2,fontweight='bold',transform=a.transAxes,ha='left',va='bottom')
 a.text(.086,1.068,name,fontsize=8.8,fontweight='bold',transform=a.transAxes,ha='left',va='bottom')
fig.text(.596,.022,'Supervised 8B minus comparator (percentage points)',ha='center',va='bottom',fontsize=8.1)
fig.legend(handles=[Line2D([],[],color=pal[i],marker=m,lw=1.12,ms=4.6)for i,m in enumerate(['o','s'])],labels=['Both eligible wordings','All five requests'],columnspacing=2.7,loc='upper center',bbox_to_anchor=(.58,1.002),frameon=False,ncol=2,handletextpad=.55,handlelength=2,fontsize=8.1)
fig.canvas.draw()
if args.audit:
 sys.path.insert(0,str(args.audit))
 from audit_panel_alignment import require_matplotlib_panel_alignment
 require_matplotlib_panel_alignment(fig,panel_ids=["a","b"],row_groups=[["a","b"]],json_out=out/'Fig09.alignment.json',tolerance_pt=1.5,gutter_tolerance_pt=1.5,strict=True)
for ext in ['svg','pdf','png']:fig.savefig(out/('Fig09.'+ext),dpi=600,facecolor='white')
if args.audit:
 subprocess.run([sys.executable,'-B','-X','utf8',args.audit/'audit_figure_collisions.py',out/'Fig09.pdf','--json-out',out/'Fig09.collision-audit.json','--overlay-pdf',out/'Fig09.collision-audit.pdf'],check=True)
