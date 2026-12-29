"""Reproduce Figure 9 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, re, os
from decimal import Decimal as D
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

STEM='Fig09'
mpl.rcParams.update({
    'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
    'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,'xtick.labelsize':8,
    'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':.6,'lines.linewidth':1.1,
    'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'PEC_AES_09',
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
    text(a,a.w/2+3,7,title,9,'center',True)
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

# Five fixed comparators. 'full' is the all-five endpoint in a single language.
# The 'all4' column of means.csv refers to a different, bilingual endpoint.
comps=[('boundRule','Event matching'),('charLR','Character LR'),
       ('probeLR','Frozen-feature LR'),('prior','Prior 8B'),('teacher','Teacher 14B')]
criteria=['both','full']
results=read('reference/derived/paired_diagnostics')
components=read('reference/derived/components')

def summary(lang,m):
    return one(components,lang=lang,target_model=m,status_model=m,mode='main')

def records(lang):
    ce=summary(lang,'CE')
    assert int(ce['n'])==5 and D(ce['full'])<=D(ce['both'])
    values=[]
    for m,label in comps:
        base=summary(lang,m)
        assert int(base['n'])==1 and D(base['full'])<=D(base['both'])
        pair=[]
        for key in criteria:
            r=one(results,lang=lang,model='CE',control=m,metric=key)
            delta,lo,hi=(D(r[v]) for v in ('delta_pp','lo95','hi95'))
            count1,count2=D(ce[key]),D(base[key])
            assert 0<=count1<=32 and 0<=count2<=32
            assert sum(int(r[k]) for k in ['positive','negative','tie'])==32
            assert delta==(count1-count2)*100/32
            assert -45<lo<=delta<=hi<90
            pair.append(tuple(float(x) if x else 0.0 for x in (count1,count2,delta,lo,hi)))
        values.append(pair)
    return values

def chart(a,lang):
    data=records(lang)
    w=a.w
    # Two series, vertically offset. Each pair compares identical order families.
    top=49; bot=a.h-30; step=(bot-top)/5
    xmin=174; xmax=w-114
    x=lambda value:xmin+(xmax-xmin)*(value+45)/135
    for j,(lab,c,xx) in enumerate([('Dual wording',blue,6),('All five requests',teal,86)]):
        mark(a,xx,24,c,j==1,j==1)
        text(a,xx+7,24,lab,8.3,bold=True,c=c)
    text(a,w-2,24,'Families passing out of 32',8.2,'right',c=gray)
    line(a,0,32,w,32)
    text(a,3,40.5,'Method',8.3,bold=True)
    text(a,107,40.5,'CE',8.25,'center',True)
    text(a,142,40.5,'Comparator',8.25,'center',True)
    text(a,(xmin+xmax)/2,40.5,'CE − comparator (percentage points)',8.2,'center',True)
    text(a,w-54,40.5,'Estimate [95% interval]',8.2,'center',True)
    rect(a,0,top+2*step,w,step,'#F7F4EB')
    for i in range(6):
        y=top+i*step
        line(a,0,y,w,y,rule,.6 if i in [0,5] else .45)
    for tick in [-40,-20,0,20,40,60,80]:
        xx=x(tick)
        line(a,xx,top,xx,bot,gray if tick==0 else '#DEE3E8',.8 if tick==0 else .46,(0,(2.8,1.9)) if tick==0 else '-')
        line(a,xx,bot,xx,bot+2,gray)
        text(a,xx,bot+7.5,('+' if tick>0 else '')+str(tick).replace('-','−'),8,'center',c=gray)
    line(a,xmin,bot,xmax,bot,gray)
    text(a,xmin,bot+21,'Comparator higher',8.05,c=gray)
    text(a,xmax,bot+21,'CE higher',8.05,'right',c=gray)
    for i,((m,label),two) in enumerate(zip(comps,data)):
        highlight=i==2
        mid=top+(i+.5)*step
        text(a,3,mid,label,8.35,bold=highlight)
        for j,(c1,c2,v,lo,hi) in enumerate(two):
            c=[blue,teal][j]
            y=mid+(-.215 if j==0 else .215)*step
            mark(a,88,y,c,j==1,j==1)
            text(a,107,y,f'{c1:.1f}',8.25,'center',highlight,c)
            text(a,142,y,f'{c2:.1f}',8.25,'center',highlight,c)
            line(a,x(lo),y,x(hi),y,c,1.2)
            for edge in [lo,hi]:line(a,x(edge),y-2.4,x(edge),y+2.4,c,.92)
            mark(a,x(v),y,c,j==1,j==1)
            text(a,w-74,y,number(v,True),8.15,'right',highlight,c)
            text(a,w-69,y,'['+number(lo)+', '+number(hi)+']',8.05,'left',highlight,c if highlight else ink)

def draw():
    fig=plt.figure(figsize=(165/25.4,148/25.4),dpi=300)
    gs=fig.add_gridspec(2,1,left=.014,right=.986,top=.986,bottom=.014,hspace=.043)
    for i,(lang,desc) in enumerate([('zh','Chinese'),('en','English')]):
        chart(panel(fig,gs[i,0],'ab'[i],desc+' work orders on the reference set'),lang)
    save(fig,column_groups=[['a','b']])

if __name__=='__main__':
    draw()
