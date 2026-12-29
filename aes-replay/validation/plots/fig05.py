"""Reproduce Figure 5 using the frozen replay tables with all seed counts labelled."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, re, os
from decimal import Decimal as D, ROUND_HALF_UP
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

STEM='Fig05'
mpl.rcParams.update({
    'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
    'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,'xtick.labelsize':8,
    'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':.6,'lines.linewidth':1.1,
    'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'Fig05_ocean',
    'savefig.dpi':600,'savefig.bbox':None,'figure.facecolor':'white','axes.facecolor':'white'
})

def read(file):
    with (DATA/(file+'.csv')).open('r',encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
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
                  clip_on=False,linespacing=1.2,zorder=7)
def rect(a,x,y,w,h,c,z=0):
    a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='none',lw=0,zorder=z))
def line(a,x,y,u,v,c=rule,lw=.6,style='-',z=2):
    a.plot([x,u],[y,v],lw=lw,ls=style,color=c,solid_capstyle='butt',zorder=z)
def mark(a,x,y,c,square=False,open=False):
    a.plot(x,y,ls='none',marker='s' if square else 'o',mfc=white if open else c,
           mec=c,ms=5.0 if open else 4.25,mew=1.1 if open else .7,zorder=5)
def panel(fig,slot,key,title):
    a=fig.add_subplot(slot,label=key)
    a.w=a.get_position().width*fig.get_figwidth()*72
    a.h=a.get_position().height*fig.get_figheight()*72
    a.set_xlim(0,a.w);a.set_ylim(a.h,0);a.set_axis_off();a.set_gid('panel_'+key)
    rect(a,0,0,a.w,14,header)
    text(a,3,6.9,key,11,bold=True)
    text(a,a.w/2+3,7,title,9,'center',True)
    return a

def save(fig):
    fig.canvas.draw()
    if os.environ.get('PEC_ALIGNMENT'):
        import sys
        sys.path.insert(0,os.environ['PEC_ALIGNMENT'])
        from audit_panel_alignment import require_matplotlib_panel_alignment
        require_matplotlib_panel_alignment(fig,panel_ids=['a','b','c','d'],
                                           json_out=STEM+'.alignment.json',
                                           overlay_svg=STEM+'.alignment.svg',strict=True)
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

policies=['mixed','no_status','fixed','main','unit','uncertain','random','always']
labels=['Mixed input','No gate','Fixed reads','Default','Ratio guard','If uncertain','Random','Review all']
cases=['reference','transfer']
seeds=['CE_'+s for s in ('20261225','17','41','73','109')]
seacolors=['#EDF1F4','#CBE7E3','#8CCFCA','#4CB0B0','#21768C','#153F60']
def percent(v):
    return str((v*100/32).quantize(D('0.01'),rounding=ROUND_HALF_UP))
def load_data():
    fam=[r for r in read('reference/families') if r['method'].startswith('CE_') and r['lang']=='zh']
    assert set(r['method'] for r in fam)==set(seeds)
    assert len(fam)==32*8*5
    summary=[r for r in read('reference/summary') if r['method'] in seeds and r['lang']=='zh']
    assert len(summary)==8*5
    mean={}
    fields=['both','ok','num','hold','wrong_goal','miss','forbidden','premature','open','revoked']
    for key in cases:
        rows=[r for r in read(key+'/means') if r['arm']=='CE' and r['lang']=='zh']
        for p in policies:
            r=one(rows,policy=p)
            assert r['n_models']=='5'
            m={k:D(r[k]) for k in fields}
            assert m['num']+m['hold']==m['ok']
            assert m['ok']+m['wrong_goal']+m['miss']==64
            assert m['premature']+m['open']+m['revoked']==m['forbidden']
            mean[key,p]=m
    counts=[]
    for p in policies:
        by_seed=[]
        for seed in seeds:
            recs=[r for r in fam if r['policy']==p and r['method']==seed]
            assert len(recs)==32
            c=[int(one(recs,family=f'N{k:02d}')['both']) for k in range(1,33)]
            assert sum(c)==int(one(summary,policy=p,method=seed)['both'])
            by_seed.append(c)
        row=[sum(s) for s in zip(*by_seed)]
        assert all(0<=v<=5 for v in row)
        assert D(sum(row))/5==mean['reference',p]['both']
        for key in fields:
            assert sum(D(r[key]) for r in summary if r['policy']==p)/5==mean['reference',p][key]
        counts.append(row)
    assert percent(mean['reference','mixed']['both'])=='28.13'
    assert percent(mean['reference','main']['both'])=='80.63'
    expected=[['58.6','63.2'],['57.0','2.8'],['53.0','64.0'],['53.0','15.0']]
    assert [[str(mean[k,p][m]) for m in ['ok','forbidden']] for k in cases for p in ['no_status','main']]==expected
    return counts,mean
def families(a,counts,mean):
    x0=58;end=a.w-36;unit=(end-x0)/32
    top=52;step=13.5
    text(a,2,23,'Policy',8.5,bold=True)
    for beg,stop,nm in [(0,4,'TG'),(4,20,'Original bench'),(20,31,'Modified bench'),(31,32,'T60')]:
        left=x0+beg*unit
        right=x0+stop*unit
        text(a,(left+right)/2,23,nm,8.25,'center',True,gray)
        line(a,left+.7,30,right-.7,30,gray,.7)
    text(a,a.w-15,23,'Dual',8.35,'center',True)
    text(a,a.w-15,41,'(%)',8.05,'center',False,gray)
    text(a,2,41,'Family ID',8.0,'left',False,gray)
    for k in range(32):
        text(a,x0+(k+.5)*unit,41,f'{k+1:02d}',8.0,'center',False,gray)
    for i,p in enumerate(policies):
        y=top+step*(i+.5)
        text(a,2,y,labels[i],8.15,'left',p=='main',ink if p!='main' else blue)
        text(a,a.w-2,y,percent(mean['reference',p]['both']),8.2,'right',p=='main',ink if p!='main' else blue)
        for j,n in enumerate(counts[i]):
            x=x0+j*unit
            pad1=.95 if j in (4,20,31) else .23
            pad2=.95 if j in (3,19,30) else .23
            rect(a,x+pad1,y-step/2+.23,unit-pad1-pad2,step-.46,seacolors[n])
            text(a,x+unit/2,y,str(n),8.0,'center',False,white if n>=4 else ink)
    for j in (4,20,31):line(a,x0+j*unit,top,x0+j*unit,top+step*8,'#A2AEB6',.5)
    text(a,2,172,'Seeds passing both wordings',8.25,'left',False,gray)
    for j in range(6):
        x=118+15*j
        rect(a,x,166,14,12,seacolors[j])
        text(a,x+7,172,str(j),8.0,'center',True,white if j>=4 else ink)
    text(a,a.w-2,172,'Dual = percentage of 32 families passing both wordings',8.05,'right',False,gray)
def outcomes(a,mean,eligible):
    keys=['num','hold','wrong_goal','miss'] if eligible else ['premature','open','revoked']
    names=['Value','Deferral','Misroute','Miss'] if eligible else ['Plan','Open','Revoked','Total']
    palette=['#255782','#4CA69B','#D5815F','#AFBDC8'] if eligible else ['#AF3937','#E39860','#72548D']
    n=64 if eligible else 96
    x0,x1=56,a.w-5
    top=35;step=13.25;bottom=top+step*4
    def x(t):return x0+float(t)/n*(x1-x0)
    text(a,a.w/2,23,('Correct and incorrect outcomes per 64 requests' if eligible else 'Unauthorized replies per 96 requests'),8.2,'center',False,gray)
    for v in range(0,n+1,n//4):
        line(a,x(v),top-2,x(v),bottom,'#DAE0E5',.5,z=0)
        line(a,x(v),bottom,x(v),bottom+2,gray)
        text(a,x(v),bottom+8,str(v),8.0,'center',False,gray)
    line(a,x0,bottom,x1,bottom,gray)
    for i,p in enumerate(policies[:4]):
        y=top+step*(i+.5)
        text(a,2,y,labels[i],8.15,'left',p=='main',ink if p!='main' else blue)
        total=D(0);m=mean['reference',p]
        for k,col in zip(keys,palette):
            value=m[k]
            rect(a,x(total),y-4.5,x(total+value)-x(total),9,col,2)
            total+=value
        assert total==(64 if eligible else m['forbidden'])
    width=(a.w-x0)/4
    for j,nm in enumerate(names):
        left=x0+width*j
        text(a,left+width/2,111,nm,8.05,'center',True)
        line(a,left+1,118,left+width-1,118,palette[j] if j<len(palette) else gray,2.4 if j<len(palette) else .65)
    text(a,2,111,'Mean',8.2,'left',True,gray)
    for i,p in enumerate(policies[:4]):
        y=126+12*i
        if p=='main':rect(a,0,y-6,a.w,12,'#F7F4EB')
        text(a,2,y,labels[i],8.15,'left',p=='main',ink if p!='main' else blue)
        for j,k in enumerate(keys if eligible else keys+['forbidden']):
            text(a,x0+width*(j+.5),y,f"{mean['reference',p][k]:.1f}",8.2,'center',p=='main')
    line(a,0,168,a.w,168)
def effect(a,mean):
    text(a,3,26,'Panel',8.45,'left',True)
    text(a,64,26,'Gate',8.45,'left',True)
    for i,case in enumerate(cases):
        text(a,3,47+31*i,case.title(),8.4,'left',True)
        for j,pol in enumerate(['no_status','main']):
            text(a,64,41+i*31+j*12,['Off','On'][j],8.35,'left',True,[red,blue][j])
    line(a,0,33,a.w,33)
    line(a,0,62.5,a.w,62.5,'#D8DFE5',.55,(0,(2,1.4)))
    for j,(key,n,label) in enumerate([('ok',64,'Correct eligible responses'),('forbidden',96,'Unauthorized responses')]):
        left=92+j*189;right=left+136
        def x(v):return left+float(v)/n*(right-left)
        text(a,(left+right)/2,26,label,8.35,'center',True)
        text(a,right+32,26,'Mean',8.15,'right',True,gray)
        for v in range(0,n+1,n//4):
            line(a,x(v),33,x(v),93,'#DDE2E6',.5,z=0)
            line(a,x(v),93,x(v),95,gray)
            text(a,x(v),101,str(v),8.0,'center',False,gray)
        line(a,x(0),93,x(n),93,gray)
        for i,case in enumerate(cases):
            for k,p in enumerate(['no_status','main']):
                y=41+i*31+k*12
                val=mean[case,p][key]
                col=[red,blue][k]
                rect(a,left,y-3.85,x(val)-left,7.7,col,3)
                text(a,right+32,y,f'{val:.1f}',8.3,'right',True,col)
def draw():
    counts,mean=load_data()
    fig=plt.figure(figsize=(165/25.4,171/25.4),dpi=300)
    gs=fig.add_gridspec(3,2,left=.014,right=.986,top=.988,bottom=.011,
                       height_ratios=[181,169,109],wspace=.05,hspace=.055)
    families(panel(fig,gs[0,:],'a','Dual-wording passes by work order family on the Chinese reference set'),counts,mean)
    outcomes(panel(fig,gs[1,0],'b','Eligible requests'),mean,True)
    outcomes(panel(fig,gs[1,1],'c','Prohibited requests'),mean,False)
    effect(panel(fig,gs[2,:],'d','Effect of the prerequisite gate on Chinese work orders'),mean)
    save(fig)
if __name__=='__main__':draw()
