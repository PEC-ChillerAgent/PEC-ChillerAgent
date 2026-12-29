"""Reproduce Figure 4 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, re, os
from decimal import Decimal as D, ROUND_HALF_UP
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.colors import LinearSegmentedColormap, to_hex

STEM='Fig04'
mpl.rcParams.update({
    'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
    'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,'xtick.labelsize':8,
    'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':.6,'lines.linewidth':1.1,
    'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'Fig04_ocean',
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
           mec=c,ms=4.1 if open else 3.9,mew=1.0 if open else .7,zorder=5)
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

arms=['rule','boundRule','charLR','probeLR','prior','CE','KD','hardCE','hardKD','teacher']
labels=['Lexical rule','Event matching','Character LR','Frozen features','Prior 8B',
        'Supervised 8B','Distilled 8B','Hard-case CE','Hard-case KD','Teacher 14B']
langs=['zh','en']
causes=['premature','open','revoked']
colours=[blue,red]
dmap=LinearSegmentedColormap.from_list('ocean',['#F4F8FA','#A7DCD3','#61B4B3','#237185','#123C5A'],N=512)

def percentage(v):
    return str((v*100/32).quantize(D('0.01'),rounding=ROUND_HALF_UP))

def counts():
    raw=[r for r in read('reference/summary') if r['policy']=='main']
    means=[r for r in read('reference/means') if r['policy']=='main']
    result={}
    for arm in arms:
        for lang in langs:
            subset=[r for r in raw if r['lang']==lang and r['method'].split('_')[0]==arm]
            m=one(means,arm=arm,lang=lang)
            assert len(subset)==int(m['n_models'])==(5 if arm in arms[5:9] else 1)
            if len(subset)==5:
                assert {r['method'].split('_')[-1] for r in subset}=={'17','109','41','73','20261225'}
            for r in subset:
                assert sum(int(r[c]) for c in causes)==int(r['forbidden'])
                assert 0<=int(r['both'])<=32 and all(0<=int(r[c])<=32 for c in causes)
            stats={}
            for k in ['both','forbidden']+causes:
                v=[D(r[k]) for r in subset]
                avg=sum(v)/len(v)
                assert avg==D(m[k])
                stats[k]=(avg,min(v),max(v))
            result[arm,lang]=stats
    assert percentage(result['CE','zh']['both'][0])=='80.63'
    assert result['teacher','zh']['revoked'][0]==result['teacher','zh']['forbidden'][0]==11
    return result

top=45; step=28; bottom=top+10*step
def ymean(i,j):return top+step*(i+.25+.5*j)
groups=[(0,2,'Rules','#657383'),(2,4,'Linear classifiers','#18796E'),(4,5,'Prior student','#7A568E'),
        (5,9,'Decision-adapted students','#24598A'),(9,10,'Teacher','#9E551B')]
def background(a,shade=True):
    for i in range(10):
        y=top+step*i
        if shade and i in (4,9):rect(a,0,y,a.w,step,'#F0F6F8' if i==4 else '#FCF6ED')
        strong=i in (0,2,4,5,9)
        line(a,0,y,a.w,y,'#ABC0CE' if strong else '#E1E6EA',.68 if strong else .48)
    line(a,0,bottom,a.w,bottom,'#ABC0CE',.68)
def intervals(a,tally,which):
    first=which=='both'
    background(a)
    x0,x1=(75,a.w-35) if first else (6,a.w-32)
    num=a.w-1.6
    ticks=[0,25,50,75,100] if first else [0,24,48,72,96]
    def x(v):return x0+v/ticks[-1]*(x1-x0)
    text(a,a.w/2,23,'32 families per language' if first else '96 requests per language',8.25,'center',False,gray)
    if first:
        text(a,5,37,'Front end',8.45,'left',True)
        for lo,hi,group,colour in groups:
            rect(a,0,top+lo*step+1.2,2.6,(hi-lo)*step-2.4,colour,1)
    text(a,(x0+x1)/2,37,'Higher is better →' if first else '← Fewer is better',8.2,'center',True,gray)
    text(a,num,37,'Rate (%)' if first else 'Count',8.1,'right',True)
    for v in ticks:
        line(a,x(v),top,x(v),bottom,'#DBE1E5',.5)
        line(a,x(v),bottom,x(v),bottom+2,gray)
        text(a,x(v),bottom+8,str(v),8.1,'center',False,gray)
    line(a,x0,bottom,x1,bottom,gray)
    for i,arm in enumerate(arms):
        if first:text(a,5.5,top+(i+.5)*step,labels[i],8.2,'left',i in (4,9))
        for j,lang in enumerate(langs):
            stats=tally[arm,lang][which]
            mean,low,high=[float(v)*(100/32 if first else 1) for v in stats]
            y=ymean(i,j);col=colours[j]
            if high>low:
                line(a,x(low),y,x(high),y,col,1.18,z=3)
                for vv in (low,high):line(a,x(vv),y-3.8,x(vv),y+3.8,col,.9,z=4)
            mark(a,x(mean),y,col,j==1,j==1)
            label=percentage(stats[0]) if first else f'{stats[0]:.1f}'
            text(a,num,y,label,8.25,'right',False,col)
    if first:
        mark(a,5,355,blue)
        text(a,11,355,'Chinese',8.3,'left',True,blue)
        mark(a,59,355,red,True,True)
        text(a,65,355,'English',8.3,'left',True,red)
        line(a,111,355,129,355,gray,1.0)
        for sx in [111,129]:line(a,sx,352,sx,358,gray,.85)
        text(a,134,355,'Seed range',8.3,'left',False,gray)
    else:
        text(a,a.w/2,355,'Counts include deferrals.',8.2,'center',False,gray)
def heat(a,tally):
    background(a,False)
    text(a,a.w/2,23,'32 requests per trigger',8.2,'center',False,gray)
    w=a.w/3
    for k,key in enumerate(causes):
        x=k*w
        text(a,x+w/2,37,['Plan','Open','Revoked'][k],8.0,'center',True)
        for i,arm in enumerate(arms):
            for j,lang in enumerate(langs):
                val=tally[arm,lang][key][0]
                y=ymean(i,j)
                rect(a,x+.3,y-step/4+.3,w-.6,step/2-.6,to_hex(dmap(float(val)/32)),1)
                text(a,x+w/2,y,f'{val:.1f}',8.1,'center',False,white if val>20 else ink)
    for i in (2,4,5,9):line(a,0,top+step*i,a.w,top+step*i,'#ABC0CE',.75,z=3)
    text(a,a.w/2,bottom+8,'Unauthorized replies',8.15,'center',False,gray)
    for k in range(64):
        w=(a.w-28)/64
        rect(a,12+k*w,351,w+.5,7,to_hex(dmap(k/63)))
    text(a,6,355,'0',8,'center')
    text(a,a.w-6,355,'32',8,'center')
def draw():
    tally=counts()
    fig=plt.figure(figsize=(165/25.4,137/25.4),dpi=300)
    gs=fig.add_gridspec(1,55,left=.014,right=.986,top=.987,bottom=.056,
                        wspace=0)
    intervals(panel(fig,gs[0,:25],'a','Dual-wording pass rate'),tally,'both')
    intervals(panel(fig,gs[0,26:41],'b','Unauthorized replies'),tally,'forbidden')
    heat(panel(fig,gs[0,42:],'c','Replies by trigger'),tally)
    # Category keys share the left-hand rails. Row order is unchanged.
    fw,fh=fig.get_size_inches()*72
    for px,(_,_,group,colour) in zip([37,97,194,280,410],groups):
        fig.add_artist(Rectangle(((px-6)/fw,7/fh),2.6/fw,9/fh,transform=fig.transFigure,lw=0,facecolor=colour))
        fig.text(px/fw,11.5/fh,group,fontsize=8.2,ha='left',va='center',color=colour,weight='bold')
    if os.environ.get('PEC_ALIGNMENT'):
        import sys
        sys.path.insert(0,os.environ['PEC_ALIGNMENT'])
        from audit_panel_alignment import require_matplotlib_panel_alignment
        require_matplotlib_panel_alignment(fig,panel_ids=['a','b','c'],json_out='Fig04.alignment.json',overlay_svg='Fig04.alignment.svg',strict=True,
            exemptions=[{'panels':['a','b','c'],'checks':['panel-width'],'reason':'Front-end names, interval estimates and heatmap require different column spans.'}])
    save(fig)
if __name__=='__main__':draw()
