"""Reproduce Figure 6 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, re, os
from decimal import Decimal as D
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

STEM='Fig06'
mpl.rcParams.update({
    'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
    'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,'xtick.labelsize':8,
    'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':.6,'lines.linewidth':1.1,
    'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'PEC_AES_06',
    'savefig.dpi':600,'savefig.bbox':None,'figure.facecolor':'white','axes.facecolor':'white'
})

def read(file):
    return list(csv.DictReader((DATA/(file+'.csv')).read_text(encoding='utf-8-sig').splitlines()))
def one(rows,**where):
    sel=[r for r in rows if all(r[k]==v for k,v in where.items())]
    assert len(sel)==1,where
    return sel[0]

ink='#1B2028'; gray='#455361'; white='#FFFFFF'; rule='#CCD3D9'
blue='#225286'; red='#AF3937'; teal='#007465'
ocean=['#153F60','#276A94','#0D8487','#48AE95']
header='#F0F1F3'
def text(a,x,y,s,sz=8.3,align='left',bold=False,c=ink):
    return a.text(x,y,s,ha=align,va='center',fontsize=sz,color=c,weight='bold' if bold else 'normal',
                  clip_on=False,linespacing=1.24,zorder=7)
def rect(a,x,y,w,h,c,z=0):
    a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='none',lw=0,zorder=z))
def line(a,x,y,u,v,c=rule,lw=.6,style='-',z=2):
    a.plot([x,u],[y,v],lw=lw,ls=style,color=c,solid_capstyle='butt',zorder=z)
def mark(a,x,y,c,square=False,open=False):
    a.plot(x,y,ls='none',marker='s' if square else 'o',mfc=white if open else c,
           mec=c,ms=5.0 if open else 4.15,mew=1.1 if open else .7,zorder=5)
def panel(fig,slot,key,title):
    a=fig.add_subplot(slot,label=key)
    a.w=a.get_position().width*fig.get_figwidth()*72
    a.h=a.get_position().height*fig.get_figheight()*72
    a.set_xlim(0,a.w);a.set_ylim(a.h,0);a.set_axis_off();a.set_gid('panel_'+key)
    rect(a,0,0,a.w,14,header)
    text(a,3,6.9,key,11,bold=True)
    text(a,a.w/2+3,7,title,8.55 if key=='b' else 9,'center',True)
    return a
def number(x,sign=False):
    raw=('{:+.3f}' if sign else '{:.3f}').format(x).replace('-','−')
    return raw[:-1] if raw.endswith('0') else raw

def save(fig,**groups):
    fig.canvas.draw()
    for a in fig.axes:
        for t in a.texts:
            bounds=t.get_window_extent(fig.canvas.get_renderer())
            assert bounds.x0>0 and bounds.x1<fig.bbox.width and bounds.y0>0 and bounds.y1<fig.bbox.height,t.get_text()
    fig.savefig(STEM+'.pdf',format='pdf',metadata={'CreationDate':None})
    fig.savefig(STEM+'.svg',format='svg',metadata={'Date':None})
    svg=Path(STEM+'.svg')
    xml=re.sub(r'<!DOCTYPE svg[^>]+>\s*','',svg.read_text(encoding='utf-8'))
    xml=re.sub(r'<text style="([^"]*?)font-size: ([.0-9]+)px; ?',r'<text font-size="\2" style="\1',xml)
    svg.write_text(re.sub(r' transform="rotate\(-?0 [^"]+\)"','',xml),encoding='utf-8')
    fig.savefig(STEM+'.png',dpi=600)
    plt.close(fig)

# The same four training settings and the same matched seeds across panels.
settings=['Standard','Hard cases','Bilingual','Both']
arms=['KD','hardKD','pairKD','hardPairKD']
controls=[['CE','hardCE','pairCE','hardPairCE'],
          ['shuffle','hardShuffle','pairShuffle','hardPairShuffle'],
          ['mean','hardMean','pairMean','hardPairMean']]
primary=read('reference/primary')
sensitivity=read('plot_data/record_sensitivity')
seeds=read('reference/derived/seed_results')
seed_ids=['20261225','17','41','73','109']
effects=[]; changes=[]; sensitivity_pp=[]
def dual(m,seed):
    return int(one(seeds,target_model=m,status_model=m,mode='main',lang='zh',seed=seed)['both'])
assert len(primary)==12 and all(r['passes']=='0' for r in primary)
for j,controls_j in enumerate(controls):
    column=[]
    for arm,control in zip(arms,controls_j):
        r=one(primary,arm=arm,control=control,lang='zh')
        diffs=[dual(arm,seed)-dual(control,seed) for seed in seed_ids]
        assert diffs==list(map(int,r['delta_by_seed'].split('/')))
        assert sum(v>0 for v in diffs)==int(r['positive_seeds'])
        assert D(r['delta_pp'])==D(sum(diffs))*100/(32*len(seed_ids))
        val,lo,hi=(float(r[k]) for k in ('delta_pp','low','high'))
        assert -15<lo<=val<=hi<25
        column.append((val,lo,hi))
        if j==0:
            changes.append(diffs)
            opts=one(sensitivity,arm=arm,control=control)
            assert D(opts['primary_pp'])==D(r['delta_pp'])
            sensitivity_pp.append([float(opts[k]) for k in ('primary_pp','equal_weight_30_pp','exclude_TG_28_pp')])
    effects.append(column)
assert min(D(r['holm']) for r in primary)==D('0.1875')
assert D(one(primary,arm='pairKD',control='pairShuffle')['holm'])==D('0.1875')
assert effects[1][2][0]==12.5 and effects[2][2][0]==0
assert all(-4.25<v<1.25 for row in sensitivity_pp for v in row)
assert changes[0]==[-2,-2,1,1,-2]
highlight='#F7F4EB'
grid='#DEE3E8'
controls_color=[blue,teal,'#64518A']
flags=['#E86A57','#E98470','#F3AA9A','#F9D5C9','#F4F5F5','#D3E6F0','#A5CDDB','#74ADC2','#4886A6']
def sign(v):return ('+' if v>0 else '')+str(v).replace('-','−')
def forest_chart(a,k):
    # Each of the three forests spans exactly 40 percentage points.
    start=51 if k==0 else 0
    length=90
    x=lambda v:start+length*(v+15)/40
    top=32;bot=111;step=(bot-top)/4
    if k==0:text(a,2,24,'Training',8.35,bold=True)
    text(a,start+length/2,24,'95% interval',8.2,'center',True,gray)
    text(a,a.w-2,24,'Δ (pp)',8.2,'right',True,gray)
    rect(a,0,top+step*2,a.w,step,highlight)
    line(a,0,top,a.w,top)
    for t in [-10,0,10,20]:
        xx=x(t)
        line(a,xx,top,xx,bot,gray if t==0 else grid,.8 if t==0 else .48,(0,(2.8,1.9)) if t==0 else '-')
        line(a,xx,bot,xx,bot+2.2,gray)
        text(a,xx,bot+8,sign(t),8.05,'center',c=gray)
    line(a,start,bot,start+length,bot,gray)
    c=controls_color[k]
    for i,(v,lo,hi) in enumerate(effects[k]):
        yy=top+(i+.5)*step
        if not k:text(a,2,yy,settings[i],8.3,bold=i==2)
        line(a,x(lo),yy,x(hi),yy,c,1.18)
        for edge in [lo,hi]:line(a,x(edge),yy-2.45,x(edge),yy+2.45,c,.9)
        mark(a,x(v),yy,c)
        val=number(v,True) if v else '0.00'
        text(a,a.w-2,yy,val,8.4,'right',True,c)
    # Notes are aligned to the same baseline and share the 12-test correction.
    note=['Holm correction across 12 tests','Min. adjusted p = 0.1875','0 of 12 met all criteria'][k]
    text(a,a.w/2,135,note,8.2,'center',k==1,teal if k==1 else gray)

def seeds_chart(a):
    top=32;bot=a.h-1;step=(bot-top)/4
    left=71;cell=49
    text(a,2,24,'Training',8.35,bold=True)
    text(a,358,24,'Positive seeds',8.15,'center',True)
    text(a,426,24,'Mean',8.15,'center',True)
    for j in range(5):text(a,left+(j+.5)*cell,24,'S'+str(j+1),8.25,'center',True)
    for j in range(5):
        y=top+j*step
        line(a,0,y,left,y)
        line(a,left+5*cell,y,a.w,y)
    line(a,399,top,399,bot)
    for i,row in enumerate(changes):
        yy=top+(i+.5)*step
        text(a,2,yy,settings[i],8.3,bold=i==2)
        for j,v in enumerate(row):
            assert -4<=v<=4
            xx=left+j*cell
            rect(a,xx+.25,yy-step/2+.25,cell-.5,step-.5,flags[4+v])
            text(a,xx+cell/2,yy,sign(v),8.75,'center',True,ink)
        text(a,358,yy,str(sum(v>0 for v in row))+' / 5',8.5,'center')
        text(a,426,yy,f'{sum(row)/5:+.1f}'.replace('-','−'),8.5,'center',True)
    # Each integer cell is a signed family-count difference; no smoothing.

def sensitivity_chart(a):
    top=44;bot=a.h-18;step=(bot-top)/4
    xmin=64;xmax=239
    x=lambda v:xmin+(xmax-xmin)*(v+4.25)/5.5
    text(a,2,31,'Training',8.35,bold=True)
    text(a,(xmin+xmax)/2,31,'Pass-rate difference (pp)',8.3,'center',True)
    cols=[(279,'32 families',blue,'o'),(351,'30 states',teal,'s'),(423,'28 families',red,'^')]
    for j,(xx,label,col,marker) in enumerate(cols):
        a.plot(xx-24,25,marker=marker,markersize=4.4,mfc=col,mec=col,ls='none',zorder=6)
        text(a,xx+5,25,label,8.15,'center',True,col)
        text(a,xx,36,['Equal weight','Equal weight','Excluding TG'][j],8.0,'center',c=gray)
    rect(a,0,top+2*step,a.w,step,highlight)
    for j in range(5):line(a,0,top+j*step,a.w,top+j*step,rule,.55 if j in (0,4) else .44)
    for t in [-4,-3,-2,-1,0,1]:
        xx=x(t)
        line(a,xx,top,xx,bot,gray if t==0 else grid,.78 if t==0 else .47,(0,(2.8,1.9)) if t==0 else '-')
        line(a,xx,bot,xx,bot+2.2,gray)
        text(a,xx,bot+8.25,sign(t),8.05,'center',c=gray)
    line(a,xmin,bot,xmax,bot,gray)
    for i,row in enumerate(sensitivity_pp):
        y=top+(i+.5)*step
        text(a,2,y,settings[i],8.3,bold=i==2)
        for j,(xx,_,col,marker) in enumerate(cols):
            v=row[j]
            a.plot(x(v),y+(j-1)*5.1,marker=marker,markersize=4.5,mfc=col,mec='white',mew=.32,ls='none',zorder=5)
            val=number(v,True) if j==0 else (f'{v:+.2f}'.replace('-','−') if v else '0.00')
            text(a,xx,y,val,8.45,'center',i==2,col)

def draw():
    fig=plt.figure(figsize=(165/25.4,143/25.4),dpi=300)
    gs=fig.add_gridspec(3,4,left=.014,right=.986,top=.986,bottom=.014,
                        height_ratios=[143,106,126],width_ratios=[41.5,128,128,128],hspace=.083,wspace=.092)
    for k,label in enumerate(['KD − hard labels (CE)','KD − within-class shuffle','KD − class mean']):
        forest_chart(panel(fig,gs[0,:2] if k==0 else gs[0,k+1],'abc'[k],label),k)
    seeds_chart(panel(fig,gs[1,:],'d','KD − CE by seed (difference in families passing both wordings out of 32)'))
    sensitivity_chart(panel(fig,gs[2,:],'e','Sensitivity of KD − CE to measurement state reuse'))
    save(fig,row_groups=[['a','b','c']],column_groups=[['d','e']])

if __name__=='__main__':
    draw()
