"""Rebuild the eight manuscript figures from the accompanying frozen summaries.
Use Python with matplotlib, pandas, numpy and Arial or a similar sans-serif font. Optional --audit points to the nature-figure scripts directory.
"""
from pathlib import Path as P
import os,json,sys,subprocess,argparse
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,Rectangle,Circle,Polygon, FancyArrowPatch
from matplotlib.lines import Line2D
from matplotlib.colors import ListedColormap, LinearSegmentedColormap
import matplotlib.font_manager as fm
arg=argparse.ArgumentParser()
arg.add_argument('--dir',type=P,default=P(__file__).resolve().parent)
arg.add_argument('--audit',type=P)
arg.add_argument('--which',default='12345678')
args=arg.parse_args()
src=args.dir/'plot_data'
out=args.dir/'figures'
out.mkdir(exist_ok=True)
qa=args.dir/'figure_checks'
if args.audit:qa.mkdir(exist_ok=True)
if args.audit:
 sys.path.insert(0,str(args.audit))
 from audit_panel_alignment import require_matplotlib_panel_alignment
def read(k):
 folder=src if (src/(k+'.csv')).is_file()else args.dir/'reference'
 return pd.read_csv(folder/(k+'.csv'),keep_default_na=False)
C='#135896';T='#007D73';O='#C24D21';G='#58697C';P1='#635493';D='#182C40';K='#344C62';I='#D6DFE8';M='#F1F6FA';S='#E5F1FC';U='#E3F4F0';W='#FFFFFF';R='#FCEFE5'
fonts={f.name for f in fm.fontManager.ttflist}
font=next(k for k in ['Arial','Liberation Sans','DejaVu Sans'] if k in fonts)
mpl.rcParams.update({'font.family':font,'font.size':7.4,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','font.weight':'normal','axes.unicode_minus':False,'axes.spines.right':False,'axes.spines.top':False,'axes.linewidth':.62,'axes.labelcolor':D,'axes.edgecolor':G,'xtick.color':K,'ytick.color':K,'text.color':D,'legend.frameon':False,'xtick.major.width':.54,'ytick.major.width':.54,'xtick.major.size':2.5,'ytick.major.size':2.5,'axes.labelsize':7.2,'xtick.labelsize':6.85,'ytick.labelsize':6.85,'legend.fontsize':7,'axes.labelpad':3,'lines.solid_capstyle':'round','figure.facecolor':'white'})
wid=468
def new(h):
 global fig,H
 H=h;fig=plt.figure(figsize=(6.5,h/72),dpi=300)
def ax(x,y,w,h,tag='',schema=False):
 a=fig.add_axes([x/wid,1-(y+h)/H,w/wid,h/H],label=tag)
 if schema:
  a.set(xlim=(0,w),ylim=(h,0));a.axis('off')
 return a
def panel(x,y,ch,title):
 fig.text(x/wid,1-y/H,ch,ha='left',va='center',color=D,fontweight='bold',fontsize=10.1,fontfamily=font)
 fig.text((x+13)/wid,1-y/H,title,ha='left',va='center',color=D,fontweight='bold',fontsize=8.6)
def ft(x,y,t,s=7,c=G,ha='left',bold=False):
 fig.text(x/wid,1-y/H,t,ha=ha,va='center',fontsize=s,color=c,weight='bold'if bold else 'normal')
def txt(a,x,y,t,s=7.4,c=D,b=False,ha='center',**kw):
 return a.text(x,y,t,fontsize=s,color=c,ha=ha,va='center',fontweight='bold' if b else 'normal',linespacing=1.36,**kw)
def box(a,x,y,w,h,col=M,ec=I,r=3,lw=.66):
 a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.04,rounding_size='+str(r),facecolor=col,edgecolor=ec,lw=lw))
def arr(a,x,y,x2,y2,c=K,dash=False):
 a.add_patch(FancyArrowPatch((x,y),(x2,y2),arrowstyle='-|>',mutation_scale=7.7,linewidth=.92,color=c,linestyle='--' if dash else '-',shrinkA=0,shrinkB=0))
def grid(a,axis='x'):
 a.set_axisbelow(True);a.grid(axis=axis,color='#DFE6ED',lw=.5)
def linekey(x,y,c,t,m='o',s=7):
 xx=x/wid; yy=1-y/H
 fig.add_artist(Line2D([xx],[yy],color=c,markersize=4.4,marker=m,transform=fig.transFigure))
 ft(x+7,y,t,s,D)
def barbox(a,x,y,w,h,title,desc,c=C,bg=S):
 box(a,x,y,w,h,bg,ec=c)
 txt(a,x+w/2,y+h*.33,title,7.55,c,True)
 txt(a,x+w/2,y+h*.70,desc,6.95,D)
def export(k):
 name='Fig%02d'%k
 fig.canvas.draw()
 # All future figures for this manuscript must use English labels.
 for label in fig.findobj(mpl.text.Text):
  value=label.get_text()
  if any(0x3400 <= ord(ch) <= 0x9fff or 0xff01 <= ord(ch) <= 0xff60 for ch in value):
   raise ValueError('Expected an English figure label: '+value)
  if label.get_visible() and value and label.get_alpha()!=0:
   bound=label.get_window_extent(fig.canvas.get_renderer())
   if bound.xmin < -1.0 or bound.xmax > fig.bbox.width+1 or bound.ymin< -1.0 or bound.ymax>fig.bbox.height+1:
    print('CHECK EDGES',name,value, list(bound.bounds))
 if args.audit:
  rows={2:['bc'],3:['ab'],4:['ab'],5:['bc'],6:['abc','de'],7:['ab'],8:['ab','cd']}
  cols={1:['abc'],8:['ac','bd']}
  rep=require_matplotlib_panel_alignment(fig,row_groups=[list(s)for s in rows.get(k,[])],column_groups=[list(s)for s in cols.get(k,[])],json_out=qa/(name+'.alignment.json'),tolerance_pt=1.5,gutter_tolerance_pt=1.5,strict=True)
 fig.savefig(out/(name+'.pdf'),dpi=600,facecolor='white')
 fig.savefig(out/(name+'.svg'),dpi=600,facecolor='white')
 fig.savefig(out/(name+'.png'),dpi=600,facecolor='white')

 if args.audit:
  for script,cmd in [('audit_pdf_text',[]),('audit_figure_collisions',['--json-out',qa/(name+'.collision.json'),'--overlay-pdf',qa/(name+'.overlay.pdf')])]:
   res=subprocess.run([sys.executable,'-B','-X','utf8',args.audit/(script+'.py'),out/(name+'.pdf'),*cmd],capture_output=True)
   mess=(res.stdout+res.stderr).decode('utf8','replace')
   (qa/(name+'.'+script+'.txt')).write_text(mess,'utf8')
   print(name,script,res.returncode,' '.join(mess.splitlines()[:2])[:133])
 plt.close(fig)
s=read('summary');s['arm']=s.method.str.split('_').str[0]
means=read('means')
a0=['rule','boundRule','charLR','probeLR','prior','CE','KD','hardCE','hardKD','teacher']
labs=['Lexical rules','Event matching','Character classifier','Frozen 8B features','8B, prior adapter','8B, supervised','8B, distilled','8B, hard-case CE','8B, hard-case KD','14B teacher']
po=['mixed','no_status','fixed','main','unit','uncertain','random','always']
pol=['Full message','No status gate','Fixed retrieval','Full system','Ratio check','Review if unknown','Random review','Review all']
cases=read('N24').set_index('method')
bank=read('tool_bank')
def one():
 new(274)
 assert cases.path['hardCE_20261225']=='CPM' and cases.path['hardKD_20261225']=='C'
 ex=bank[(bank.record=='S20')&(bank['mode']=='feedback')].set_index('goal')
 panel(4,9,'a','Selecting the current instruction');ft(463,9,'Order N24    /    Chiller U24    /    Wording B',7.2,G,'right')
 a=ax(4,21,460,53,'a',True)
 box(a,.5,.6,459,51.8,M,I)
 a.plot([21,435],[23,23],color='#99AEC0',lw=1.1)
 for x,time,task,col in [(66,'07:51    U24','Earlier request for cooling load',G),(229,'08:04    U24','Latest request for heat balance',C),(389,'08:11    U99','COP for a different chiller',G)]:
  a.scatter(x,23,s=34,c=col,edgecolors='white',linewidths=.8,zorder=5)
  txt(a,x,11,time,7.55,col,True);txt(a,x,38,task,7.55,col,x==229)
 panel(4,88,'b','Identifying the target and checking the prerequisite');ft(463,88,'Hard-case CE 8B    /    Seed 20261225',7.1,G,'right')
 a=ax(4,100,460,73,'b',True)
 barbox(a,1,1,111,30,'Current request','Find the heat balance residual')
 barbox(a,1,42,111,30,'Event log','Timestamp source changed',T,U)
 barbox(a,133,1,101,30,'Target selection','Q    H    K    B    U')
 barbox(a,133,42,101,30,'Prerequisite status','Done    Open    Unknown',T,U)
 for y,c in [(16,C),(57,T)]:arr(a,114,y,130,y,c);arr(a,236,y,256,y,c)
 txt(a,267,16,'B',8.7,C,True);txt(a,267,57,'Done',7.4,T,True)
 for y,c in [(16,C),(57,T)]:arr(a,282,y,300,36.5,c)
 a.add_patch(Polygon([[302,36.5],[321,17],[340,36.5],[321,56]],fc='#F5F2FA',ec=P1,lw=.85))
 txt(a,321,36.5,'AND',8.2,P1,True)
 arr(a,342,36.5,361,16,T);arr(a,342,36.5,361,57,O,True)
 barbox(a,364,1,95,30,'Retrieve evidence','Valid task, step complete',T,U)
 barbox(a,364,42,95,30,'Stop','Blocked or no task',O,R)
 panel(4,188,'c','Retrieving evidence and verifying the answer');ft(463,188,'L20    /    Power and water readings are out of sync',7,G,'right')
 a=ax(4,200,460,71,'c',True)
 for x,w,n,desc,c,bg in [(1,78,'C   Condenser',ex.loc['H','case_value'],C,S),(97,78,'P   Power meter','Check scope',C,S),(193,78,'M   Follow-up','Time mismatch',P1,'#F3F0FA'),(289,72,'Verify receipts','C → P → M',T,U),(379,80,'Defer','Need aligned data',T,U)]:
  barbox(a,x,3,w,34,n,desc,c,bg)
 for x in [81,177,273,363]:arr(a,x,20,x+13,20)
 box(a,1,46,458,23,'#F5F8FA',I)
 txt(a,12,57,'Default paths',7.25,K,True,'left')
 for x,t in [(111,'Cooling load   E'),(197,'Heat rejection   C'),(291,'Chiller COP   P → E'),(403,'Residual   C → P → E')]:txt(a,x,57,t,7.05,D)
 export(1)
def two():
 new(251)
 panel(4,9,'a','Low-rank adaptation of the final block');ft(464,9,'192 bilingual pairs    /    5 seeds per training condition',7,G,'right')
 a=ax(4,21,460,99,'a',True)
 box(a,.5,.5,459,98,'#F6F9FC',I)
 barbox(a,8,11,88,34,'8B + prior adapter','Frozen backbone',G,M)
 barbox(a,120,11,91,34,'Frozen residual','Base vector h',G,M)
 arr(a,98,28,117,28)
 arr(a,213,28,242,28)
 a.add_patch(Circle((254,28),9,fc=W,ec=C,lw=.82))
 a.plot([249,259],[28,28],lw=.9,c=C);a.plot([254,254],[23,33],lw=.9,c=C)
 arr(a,265,28,288,28)
 barbox(a,291,11,84,34,'Norm and projection','5 targets or 3 states',C,S)
 arr(a,377,28,392,28)
 barbox(a,395,11,57,34,'Student','8B',C,S)
 a.plot([106,106],[28,71],lw=.82,c=C);arr(a,106,71,122,71,C)
 for x,y,n,m in [(126,64,6,3),(163,57,3,6)]:
  for i in range(n):
   for j in range(m):a.add_patch(Rectangle((x+i*4.5,y+j*4.5),4.1,4.1,fc=S if i+j<4 else '#AFCEEA',ec=C,lw=.32))
 txt(a,139,88,'A',7.2,C,True);txt(a,169,91,'B',7.2,C,True)
 txt(a,216,73,'2 BAx',8.5,C,True);a.plot([237,254],[73,73],c=C,lw=.85);arr(a,254,73,254,40,C)
 txt(a,59,74,'Input x  /  12,288 features',7.15,C)
 barbox(a,291,56,84,34,'14B teacher','Soft labels at T = 2',P1,'#F2F0F9')
 arr(a,377,73,392,73,P1,True);arr(a,423,47,423,54,C)
 barbox(a,395,56,57,34,'Loss','CE or KD',T,U)
 panel(4,135,'b','Training cross-entropy');panel(247,135,'c','Training accuracy')
 hist=read('history')
 for j,v in enumerate(['ce','accuracy']):
  a=ax(37+240*j,151,182,72,'bc'[j]);grid(a,'y')
  for arm,c,mark in [('CE',C,'o'),('KD',O,'s')]:
   data=hist[hist.arm==arm].pivot(index='epoch',columns='seed',values=v).to_numpy()*(100 if j else 1)
   a.fill_between(range(1,11),data.min(1),data.max(1),color=c,alpha=.13,linewidth=0)
   a.plot(range(1,11),data.mean(1),c=c,marker=mark,ms=3.1,mew=.48,mec='white',lw=1.2)
  a.set(xlim=(.7,10.3),xticks=[1,2,4,6,8,10],xlabel='Epoch',ylabel='Accuracy (%)' if j else 'Cross-entropy',ylim=(73,100) if j else (.05,.71),yticks=[75,80,85,90,95,100]if j else [.1,.3,.5,.7])
  if j==0:
   linekey(127,135,C,'Supervised','o',6.84);linekey(185,135,O,'Distilled','s',6.84)
 export(2)
def three():
 new(265)
 panel(4,9,'a','Calculated heat rates');panel(241,9,'b','Heat balance residual')
 u=read('bench')
 assert len(u)==16
 v=lambda f:u[f].astype(float).to_numpy()
 a=ax(42,24,177,80,'a');b=ax(277,24,177,80,'b')
 grid(a,'both');grid(b,'y')
 x=v('supply_sum_kW');y=v('rejection_kW');r=y-x
 a.plot([80,440],[80,440],ls='--',lw=.92,c=G)
 a.scatter(x,y,s=18,c=C,edgecolors='white',lw=.48,zorder=4)
 a.set(xlim=(80,440),ylim=(80,440),xticks=[100,200,300,400],yticks=[100,200,300,400],xlabel='Cooling load + chiller power (kW)',ylabel='Heat rejection (kW)')
 ft(213,9,'Dashed line, H = Q + P',6.75,G,'right')
 b.axhline(0,lw=.8,c=G,ls='--')
 b.vlines(range(1,17),0,r,lw=1.2,color='#B4C5DC')
 flag=u.outside.to_numpy().astype(bool)
 for q,c,m in [(False,C,'o'),(True,O,'D')]:
  b.scatter(np.arange(1,17)[flag==q],r[flag==q],marker=m,c=c,ec=W,lw=.44,s=16,zorder=4)
 linekey(387,9,O,'Outside tolerance','D',6.86)
 b.set(xlim=(.25,16.75),ylim=(-31.5,2.0),xticks=[1,4,8,12,16],yticks=[-30,-20,-10,0],xlabel='Test bench record',ylabel='Residual (kW)')
 panel(4,144,'c','Retrieval outcomes for a known target')
 linekey(293,144,C,'Value','s');linekey(337,144,'#E1AC59','Deferral','s');linekey(397,144,'#ACB7C4','Rejected','s')
 a=ax(78,172,382,71,'c')
 rec=['S%02d'%k for k in list(range(1,28))+[29,30,28]]
 gorder='QHKB'
 def item(mode,g,n):
  a=bank[(bank['mode']==mode)&(bank.record==n)&(bank.goal==g)].iloc[0]
  return 2 if a.verdict!='accept' else 0 if a.number else 1
 z=np.array([[item(mode,g,n)for n in rec]for mode in ['feedback','fixed']for g in gorder])
 a.pcolormesh(np.arange(31),np.arange(9),z,cmap=ListedColormap([C,'#E1AC59','#ACB7C4']),vmin=0,vmax=2,edgecolors='white',linewidths=.39)
 a.set(xlim=(0,30),ylim=(8,0),xticks=np.arange(.5,30,1),xticklabels=[str(i)for i in range(1,28)]+['1','2','60'],yticks=np.arange(.5,8,1),yticklabels=['Q','H','K','B']*2)
 a.tick_params(length=0,pad=2.8,labelsize=6.5)
 for sp in a.spines.values():sp.set_visible(False)
 for l in [16,27,29]:a.axvline(l,color=W,lw=1.6)
 a.axhline(4,c=W,lw=2.2)
 for i,l in enumerate(['Sequential','Fixed']):ft(9,189+35.5*i,l,7.45,K,'left',True)
 for x1,x2,label in [(0,16,'Original test bench records'),(16,27,'Controlled changes'),(27,29,'TG'),(29,30,'T')]:
  xx=lambda x:78+382*x/30
  fig.add_artist(Line2D([xx(x1)+1,xx(x2)-1],[1-169/H]*2,color=G,lw=.6,transform=fig.transFigure))
  ft(xx((x1+x2)/2),161,label,6.88,G,'center')
 ft(269,260,'Measurement state',6.95,D,'center')
 export(3)
def four():
 new(233)
 panel(4,10,'a','Pass rate for both wordings');panel(274,10,'b','Unauthorized responses')
 linekey(157,10,C,'Chinese','o');linekey(214,10,O,'English','s')
 y=np.arange(len(a0))[::-1]
 for j,(field,den,ma,tk)in enumerate([('both',32,100,20),('forbidden',96,75,15)]):
  a=ax(93+j*195,28,169,174,'ab'[j])
  grid(a);a.spines['left'].set_visible(False)
  for i in [4.5,.5]:a.axhline(i,lw=.65,color=I)
  for ii,(lg,c,m)in enumerate([('zh',C,'o'),('en',O,'s')]):
   for yi,arm in zip(y,a0):
    vv=s[(s.arm==arm)&(s.lang==lg)&(s.policy=='main')][field].to_numpy()*100/den
    yy=yi+(.13 if ii==0 else -.13)
    if len(vv)>1:
     a.plot([vv.min(),vv.max()],[yy]*2,lw=1.15,c=c,alpha=.79)
     a.plot([vv.min(),vv.max()],[yy]*2,marker='|',lw=0,ms=3.5,mew=.78,c=c)
    a.scatter(vv.mean(),yy,marker=m,s=17,c=c,edgecolors='white',linewidths=.48,zorder=4)
  a.set(xlim=(-ma*.037,ma*1.045),xticks=np.arange(0,ma+1,tk),ylim=(-.53,9.53),yticks=y,yticklabels=labs if j==0 else [],xlabel=('Orders passing both wordings (%)' if not j else 'Prohibited requests answered (%)'))
  a.tick_params(axis='y',length=0,labelsize=7.25,pad=6)
  if not j:
   for r in [5,8]:a.get_yticklabels()[r].set_color(C);a.get_yticklabels()[r].set_fontweight('bold')
 export(4)
def five():
 new(254)
 panel(4,9,'a','Supervised 8B across eight execution policies')
 ft(316,9,'Seeds passing',6.9,K)
 cmap=LinearSegmentedColormap.from_list('count',[M,'#8DBED6','#13558C'],N=6)
 for j in range(6):
  x=385+13*j
  fig.add_artist(Rectangle(((x-5.7)/wid,1-14.6/H),11.5/wid,11.5/H,transform=fig.transFigure,color=cmap(j)))
  ft(x,9,str(j),6.6,D if j<=3 else W,'center')
 f=read('families')
 f=f[f.method.str.startswith('CE_')&(f.lang=='zh')]
 m=f.groupby(['policy','family']).both.sum().unstack().loc[po]
 a=ax(71,28,388,79,'a')
 a.pcolormesh(np.arange(33),np.arange(9),m.to_numpy(),cmap=cmap,vmin=0,vmax=5,edgecolors='white',linewidths=.47)
 a.set(ylim=(8,0),xlim=(0,32),yticks=np.arange(.5,8,1),yticklabels=pol,xticks=np.arange(.5,32,1),xticklabels=['%02d'%i for i in range(1,33)])
 a.tick_params(length=0,pad=3,labelsize=6.5)
 for sp in a.spines.values():sp.set_visible(False)
 for l in [4,20,31]:a.axvline(l,color=W,lw=1.9)
 a.get_yticklabels()[3].set_color(C);a.get_yticklabels()[3].set_fontweight('bold')
 ft(264,127,'Work order (N01–N32)',7,D,'center')
 panel(4,145,'b','Outcomes for eligible requests');panel(252,145,'c','Sources of unauthorized responses')
 linekey(43,161,C,'Value','s');linekey(88,161,T,'Deferral','s');linekey(130,161,O,'Wrong target','s');linekey(190,161,'#A9B7C7','Missed','s')
 linekey(288,161,'#BB4826','Planned only','s');linekey(353,161,'#DE9741','Unfinished','s');linekey(418,161,P1,'Revoked','s')
 for j,(keys,colors) in enumerate([(['num','hold','wrong_goal','miss'],[C,T,O,'#A9B7C7']),(['premature','open','revoked'],['#BB4826','#DE9741',P1])]):
  a=ax(69+231*j,174,158,53,'bc'[j]);grid(a)
  m=means[(means.arm=='CE')&(means.lang=='zh')].set_index('policy').loc[po[:4]]
  beg=np.zeros(4);y=np.arange(4)[::-1]
  for field,c in zip(keys,colors):
   a.barh(y,m[field],left=beg,color=c,height=.60,linewidth=0);beg+=m[field].to_numpy()
  a.set(xlim=(0,65),xticks=[0,16,32,48,64],ylim=(-.5,3.5),yticks=y,yticklabels=pol[:4],xlabel=['Mean count per 64 eligible requests','Mean count per 96 prohibited requests'][j])
  a.tick_params(axis='y',length=0,labelsize=6.95)
  a.get_yticklabels()[-1].set_color(C);a.get_yticklabels()[-1].set_fontweight('bold')
 export(5)
def six():
 new(252)
 A=['KD','hardKD','pairKD','hardPairKD'];lab=['Standard','Hard cases','Bilingual','Both']
 pri=read('primary').set_index(['arm','control']).loc[[('KD','CE'),('hardKD','hardCE'),('pairKD','pairCE'),('hardPairKD','hardPairCE')]]
 order=read('primary')
 masks=['ce','shuffle','mean'];yy=np.arange(4)[::-1]
 for j,title in enumerate(['Hard labels','Shuffled within class','Class means']):
  panel(54+139*j,10,'abc'[j],title)
  a=ax(61+139*j,27,117,76,'abc'[j]);grid(a)
  v=order[order.control.str.lower().str.endswith(masks[j])].set_index('arm').loc[A]
  a.axvline(0,c=K,lw=.85,ls='--')
  a.errorbar(v.delta_pp,yy,xerr=[v.delta_pp-v.low,v.high-v.delta_pp],fmt='o',ms=4.25,color=[C,T,P1][j],elinewidth=1.2,capsize=2,capthick=.85,mec=W,mew=.55)
  a.set(xlim=(-12.5,25),ylim=(-.48,3.48),xticks=[-10,0,10,20],yticks=yy,yticklabels=lab if j==0 else [])
  a.tick_params(axis='y',length=0,labelsize=7.35,pad=6)
  a.spines['left'].set_visible(False)
 ft(257,127,'Pass rate for both wordings, distilled minus control (percentage points)',7.45,D,'center')
 panel(4,147,'d','Changes by seed');ft(226,147,'Net change in orders passed',6.85,G,'right')
 a=ax(62,167,153,63,'d')
 mat=np.array([[int(x)for x in t.split('/')]for t in pri.delta_by_seed])
 a.pcolormesh(np.arange(6),np.arange(5),mat,cmap=LinearSegmentedColormap.from_list('diff',[O,'#FAFAF9',C]),vmin=-4,vmax=4,ec=W,lw=1)
 for (i,j),val in np.ndenumerate(mat):txt(a,j+.5,i+.5,'%+d'%val if val else '0',7.7,W if abs(val)>=3 else K,abs(val)>=3)
 a.set(xticks=np.arange(5)+.5,xticklabels=['S1','S2','S3','S4','S5'],yticks=np.arange(4)+.5,yticklabels=lab,xlim=(0,5),ylim=(4,0))
 for sp in a.spines.values():sp.set_visible(False)
 a.tick_params(length=0,pad=4,labelsize=7.16)
 panel(253,147,'e','Sensitivity to record reuse');ft(463,147,'Percentage points',6.8,G,'right')
 ed=read('record_sensitivity');ed=ed[ed.control.str.endswith('CE')].set_index('arm').loc[A]
 a=ax(305,167,153,63,'e')
 a.axvline(0,color=G,lw=.77,ls='--');grid(a)
 for i,(field,c,m,text) in enumerate([('primary_pp',C,'o','32 orders'),('equal_weight_30_pp',T,'s','30 states, equal weights'),('exclude_TG_28_pp',O,'^','Without TG')]):
  a.scatter(ed[field],yy+(.21-i*.21),marker=m,c=c,s=16,lw=.47,ec=W,zorder=4)
  linekey([259,311,407][i],159,c,text,m,6.45)
 a.set(xlim=(-4.25,1.25),xticks=[-4,-3,-2,-1,0,1],ylim=(-.53,3.53),yticks=yy,yticklabels=lab)
 a.spines['left'].set_visible(False);a.tick_params(axis='y',length=0,labelsize=6.82,pad=5)
 export(6)
def seven():
 new(218)
 panel(4,10,'a','Proposals accepted by the verifier');panel(249,10,'b','Valid receipts for the wrong target')
 a=ax(88,38,141,167,'a')
 v=read('verifier_summary').set_index('test').loc[['clean','wrong_id','wrong_receipt','duplicate','missing','misquoted','value_plus_one','wrong_unit','invented_number','wrong_intent']]
 x=v[['accepted_verdict','accepted_no_version','accepted_no_content']].to_numpy()/v.n.to_numpy()[:,None]
 a.pcolormesh(np.arange(4),np.arange(11),x,cmap=ListedColormap([M,C]),vmin=0,vmax=1,edgecolors=W,linewidth=1.04)
 for (i,j),vv in np.ndenumerate(x):
  txt(a,j+.5,i+.5,str(round(vv*100))+'%',7.05,W if vv else G,bool(vv))
 a.set(xlim=(0,3),ylim=(10,0),xticks=np.arange(3)+.5,yticks=np.arange(10)+.5,xticklabels=['Full','No ID\ncheck','No content\ncheck'],yticklabels=[f'{t}  ({n})'for t,n in zip(['Valid','Wrong ID','Altered receipt','Repeat read','Missing receipt','Wrong path','Altered value','Wrong unit','Invented value','Hidden mismatch'],v.n)])
 a.xaxis.tick_top();a.tick_params(length=0,pad=4,labelsize=6.95)
 for sp in a.spines.values():sp.set_visible(False)
 for y in [1,9]:a.axhline(y,color='#8399AB',lw=.64)
 for i in [0,9]:a.get_yticklabels()[i].set_fontweight('bold')
 a.get_yticklabels()[-1].set_color(O)
 b=ax(249,38,215,167,'b',True)
 ft(356,27,'N24    /    Wording B in Chinese    /    Seed S1',6.9,G,'center')
 box(b,2,1,211,25,M,I)
 txt(b,107,13.5,'Requested quantity    B, heat balance residual',7.8,D,True)
 t=bank[(bank.record=='S20')&(bank['mode']=='feedback')].set_index('goal')
 for i,(arm,title,p1,p2,outcome,col,bgc)in enumerate([('hardCE_20261225','Hard-case CE','B   Balance residual','Time mismatch','Correct deferral',T,U),('hardKD_20261225','Hard-case KD','H   Heat rejection',t.loc['H','case_value'],'Wrong quantity',O,R)]):
  xx=51+112*i
  arr(b,xx,27,xx,36,col)
  box(b,xx-48,39,96,52,bgc,col)
  txt(b,xx,49,title,7.5,col,True)
  txt(b,xx,64,p1,7.23,D)
  txt(b,xx,80,'Read    '+' → '.join(cases.loc[arm,'path']),7,D)
  arr(b,xx,93,xx,102,col)
  box(b,xx-48,105,96,34,M,I)
  txt(b,xx,115,'Verified',7.25,K,True);txt(b,xx,129,p2,7.15,D)
  txt(b,xx,149,outcome,7.6,col,True)
  r0=cases[cases.index.str.startswith(arm.split('_')[0]+'_')]
  assert len(r0)==5
  txt(b,xx,163,'Correct in %d of 5 seeds'%r0.ok.sum(),7,G)
 export(7)
def eight():
 new(251)
 panel(4,10,'a','Latency per request');panel(244,10,'b','Sequential and batch throughput')
 a=ax(42,38,175,61,'a');grid(a,'y')
 wall=read('wall_samples');W0=read('wall').set_index('model')
 for j,(k,c,m,n) in enumerate([('small',C,'o','8B'),('large',G,'s','14B'),('hybrid',O,'^','Review if unknown')]):
  dat=wall[(wall.model==k)&(wall['index']>0)&(wall.n==1)]
  assert len(dat)==10
  a.plot(dat['index']+(j-1)*.12,dat.seconds,marker=m,ms=4.1,c=c,mec=W,mew=.4,lw=.7 if j!=2 else 0)
  linekey([51,95,140][j],25,c,n,m)
 a.set(xticks=[1,2,3,4,5,6,7,8,9,10],yticks=[0,15,30,45,60],ylim=(0,60),xlim=(.4,10.6),xlabel='Request index (first request excluded)',ylabel='Latency (s)')
 a=ax(282,38,175,61,'b');grid(a)
 for j,(field,c,t)in enumerate([('steady_jobs_min',G,'Sequential'),('batch_jobs_min',T,'Batch of 10')]):
  linekey(308+64*j,25,c,t,'s')
  vals=W0.loc[['small','large'],field].astype(float)
  a.barh(np.array([1,0])+.15-.30*j,vals,color=c,height=.235)
 a.set(xlim=(0,30),xticks=[0,5,10,15,20,25,30],yticks=[0,1],yticklabels=['14B','8B'],ylim=(-.47,1.47),xlabel='Throughput (orders/min)')
 panel(4,138,'c','Retrieval and verification time');panel(244,138,'d','Verification alone')
 z=read('cpu_samples')
 for j,keys in enumerate([['feedback_unchecked','feedback_verified','fixed_verified'],['valid_verify','invalid_verify']]):
  a=ax(42+240*j,157,175,62,'cd'[j])
  grid(a,'y')
  for i,fld in enumerate(keys):
   d=z[z.name==fld].sort_values('rep')
   val=(d.total_ns/d.n/1000).to_numpy()
   x=np.linspace(i-.24,i+.24,len(d));c=[G,C,T][i]if j==0 else [C,O][i]
   a.scatter(x,val,c=c,s=5.3,alpha=.71,linewidths=0)
   a.hlines(np.median(val),i-.34,i+.34,color=D,lw=1.35)
  a.set(xticks=range(len(keys)),xticklabels=['Sequential\nunchecked','Sequential\nverified','Fixed\nverified']if j==0 else ['Valid','Corrupted'],ylabel='Time (μs/item)',xlim=(-.53,len(keys)-.47))
  a.set_ylim(bottom=0)
 export(8)

if __name__=='__main__':
 for k,fn in enumerate([one,two,three,four,five,six,seven,eight],1):
  if str(k) in args.which:fn()
