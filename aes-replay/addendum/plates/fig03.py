"""Reproduce Figure 3 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, re, os

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt

from matplotlib.patches import Rectangle

STEM='Fig03'
mpl.rcParams.update({
    'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
    'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,'xtick.labelsize':8,
    'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':.6,'lines.linewidth':1.1,
    'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'Fig03_ocean',
    'savefig.dpi':600,'savefig.bbox':None,'figure.facecolor':'white','axes.facecolor':'white'
})

from collections import Counter
from statistics import median

def read(file):
    return list(csv.DictReader((DATA / (file+'.csv')).read_text(encoding='utf-8-sig').splitlines()))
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
                  clip_on=False,linespacing=1.1,zorder=7)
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
    # Express the quarter-turn by its exact matrix for SVG editing tools.
    def quarter_turn(m):
        x,y=map(float,m.groups())
        return f'matrix(0 -1 1 0 {x-y:.8f} {x+y:.8f})'
    xml=re.sub(r'rotate\(-90 ([\d.]+) ([\d.]+)\)',quarter_turn,xml)
    svg.write_text(re.sub(r' transform="rotate\(-?0 [^"]+\)"','',xml),encoding='utf-8')
    fig.savefig(STEM+'.png',dpi=600)
    plt.close(fig)

# A measurement is one state reused across four calculation targets.
# Original S28 belongs to T60. The two TG records are S29 and S30.
bench=read('plot_data/bench')
bank=read('plot_data/tool_bank')
execution=read('plot_data/execution_checks')
paths=read('reference/derived/retrieval')
assert [r['id'] for r in bench]==['L%02d'%i for i in range(1,17)]
assert [r['id'] for r in bench if r['outside']=='1']==['L01','L02','L03','L10']
assert all(abs(float(r['rejection_kW'])-float(r['supply_sum_kW'])-float(r['residual_kW']))<1e-5 for r in bench)
outcomes={}
state_order=list(range(1,28))+[29,30,28]
codes='QHKB'
for mode in ['feedback','fixed']:
    for i in state_order:
        for code in codes:
            r=one(bank,mode=mode,goal=code,record='S%02d'%i)
            outcome='reject' if r['verdict']!='accept' else 'value' if r['number']=='1' else 'defer'
            outcomes[mode,i,code]=outcome
            assert i>16 or outcome=='value'
            ref=one(paths,state=r['record'],goal=code)
            assert (outcome=='value')==(ref['answer']=='value')
            if mode=='fixed':
                assert (outcome=='reject')==(ref['fixed_result']!='pass')
counts=[[sum(outcomes[m,i,k]==o for i in state_order for k in codes)
         for o in ('value','defer','reject')] for m in ('feedback','fixed')]
assert counts==[[87,33,0],[87,10,23]] and len(bank)==240
assert Counter(r['fixed_result'] for r in paths)=={'pass':97,'M':13,'D':6,'order':4}
assert len(execution)==len(paths)==120
for r in execution:
    p=one(paths,state=r['state'],goal=r['goal'])
    assert r['sequential_verdict']=='accept' and r['answer_equal']=='1'
    assert r['sequential']==p['seq'] and r['batch']==p['batch']
    assert (r['batch_verdict']=='accept')==(r['sequential']==r['batch'])
assert Counter(r['batch_verdict'] for r in execution)=={'accept':103,'M':13,'sequence':4}
matched=sum(r['batch_verdict']=='accept' for r in execution)
totals=[sum(int(r[k]) for r in paths) for k in ['reads_seq','reads_batch','waves_seq','waves_batch']]
assert totals==[208,229,208,139]
mn=median(float(r['residual_kW']) for r in bench)
assert round(mn,2)==-16.87
pale='#E3EEF8'; mint='#D7F1EB'; rose='#FBE3DF'
def axislabel(a,x,y,label):
    a.text(x,y,label,ha='center',va='center',rotation=90,rotation_mode="anchor",fontsize=8.4,color=ink,zorder=7)

def rate(a):
    # Equal data scales in x and y keep the equality line at 45 degrees.
    w=a.w; top=35; left=35; side=min(a.h-67,w-left-2)
    base=top+side
    sx=lambda v:left+(v-75)*side/375
    sy=lambda v:base-(v-75)*side/375
    line(a,14,24,32,24,gray,.87,(0,(3,2)))
    text(a,38,24,'Heat balance, H = Q + P',8.1,c=gray)
    for n in [100,200,300,400]:
        line(a,sx(n),base,sx(n),top,rule,.5)
        line(a,left,sy(n),left+side,sy(n),rule,.5)
        line(a,left-2.5,sy(n),left,sy(n),gray)
        line(a,sx(n),base,sx(n),base+2.5,gray)
        text(a,left-4.5,sy(n),str(n),8,'right')
        text(a,sx(n),base+9,str(n),8,'center')
    line(a,left,base,left+side,base,gray,.71)
    line(a,left,base,left,top,gray,.71)
    line(a,left,base,left+side,top,gray,.86,(0,(3,2)))
    axislabel(a,5,top+side/2,'Heat rejection H (kW)')
    text(a,left+side/2,base+23,'Cooling duty + power (kW)',8.25,'center')
    for r in sorted(bench,key=lambda x:x['outside']):
        out=r['outside']=='1'
        x,y=sx(float(r['supply_sum_kW'])),sy(float(r['rejection_kW']))
        a.plot(x,y,ls='none',marker='D' if out else 'o',ms=4.85 if out else 4.1,mfc=red if out else blue,mew=.46,mec=white,zorder=4)

def residual(a):
    w=a.w;top=35;left=36;right=w-2;bottom=top+min(a.h-67,125)
    yy=lambda v:top-v*(bottom-top)/32
    xx=lambda i:left+(i+.5)*(right-left)/16
    mark(a,12,24,blue)
    text(a,20,24,'Within tolerance',8.2)
    a.plot(105,24,marker='D',ms=4.6,mfc=red,mec=red)
    text(a,114,24,'Outside workbook tolerance',8.2)
    axislabel(a,5,(top+bottom)/2,'Residual B (kW)')
    for n in (0,-10,-20,-30):
        text(a,left-5,yy(n),str(n).replace('-','−'),8,'right')
        line(a,left-2.5,yy(n),left,yy(n),gray)
        line(a,left,yy(n),right,yy(n),gray if n==0 else rule,.7 if n==0 else .5,(0,(3,2)) if n==0 else '-')
    line(a,left,top,left,bottom,gray,.7)
    # Values are relative to a measured quantity. Tolerance is a separate workbook flag.
    for i,r in enumerate(bench):
        sel=r['outside']=='1'
        color=red if sel else blue
        x=xx(i); y=yy(float(r['residual_kW']))
        line(a,x,top+.8,x,y,'#D78178' if sel else '#94B0D0',1.2)
        a.plot(x,y,marker='D' if sel else 'o',ms=5.2,mfc=color,mec=white,mew=.56,zorder=5)
        text(a,x,bottom+8,r['id'][1:],8,'center',sel,color if sel else ink)
    line(a,left,bottom,right,bottom,gray,.7)
    text(a,(left+right)/2,bottom+23,'Test bench record (L01–L16)',8.25,'center')
    text(a,w-3,yy(-25),'Median  '+f'{mn:.2f}'.replace('-','−')+' kW',8.0,'right',False,gray)

def symbol(a,x,y,wt,ht,outcome):
    col,bg={'value':(blue,pale),'defer':(teal,mint),'reject':(red,rose)}[outcome]
    rect(a,x-wt/2+.36,y-ht/2+.3,wt-.72,ht-.6,bg)
    if outcome=='value':
        a.plot(x,y,marker='o',ms=3.7,mfc=col,mec=col,mew=.35,zorder=4)
    elif outcome=='defer':
        line(a,x-2.65,y,x+2.65,y,col,1.38)
    else:
        for sign in (-1,1):
            line(a,x-2.2,y-2.2*sign,x+2.2,y+2.2*sign,col,1.13)

def matrix(a):
    w=a.w
    for x,lab,outcome in [(9,'Numerical value','value'),(105,'Verified deferral','defer'),(197,'Rejected path','reject')]:
        symbol(a,x,24,12,10,outcome)
        text(a,x+9,24,lab,8.15)
    text(a,w-1,24,'30 states × 4 targets per policy',8.1,'right',False,gray)
    left=65;dt=(w-left-62)/27;cs=(w-left-27*dt)/3
    bounds=[left]+[left+(i+1)*dt for i in range(27)]+[w-2*cs,w-cs,w]
    for i,j,group in [(0,16,'Original test bench'),(16,27,'Modified test bench'),(27,30,'Archived')]:
        text(a,(bounds[i]+bounds[j])/2,39,group,8.25,'center',True)
        line(a,bounds[i]+1,45,bounds[j]-1,45,gray,.68)
    text(a,2,52,'Policy',8.15,bold=True)
    for j,code in enumerate(['%02d'%i for i in range(1,28)]+['TG1','TG2','T60']):
        text(a,(bounds[j]+bounds[j+1])/2,52,code,8,'center')
    top=59;step=(a.h-top-34)/8
    for p,policy in enumerate(['Sequential','Fixed']):
        yy=top+4*step*p
        text(a,2,yy+step*2,policy,8.15,bold=True)
        for j,k in enumerate(codes):
            y=yy+(j+.5)*step
            text(a,left-9,y,k,8.3,'center',True)
            for index,i in enumerate(state_order):
                x=(bounds[index]+bounds[index+1])/2
                symbol(a,x,y,bounds[index+1]-bounds[index],step,outcomes[['feedback','fixed'][p],i,k])
    for i in [0,4,8]:line(a,0,top+i*step,w,top+i*step,gray if i==4 else rule,.68)
    for j in (16,27):line(a,bounds[j],top,bounds[j],top+8*step,gray,.65)
    for j,name in enumerate(['Sequential','Fixed']):
        vals,defers,rejected=counts[j]
        x=1 if j==0 else 222
        text(a,x,a.h-23,name,8.15,bold=True)
        text(a,x+52 if j==0 else x+30,a.h-23,f'{vals} values, {defers} deferrals, {rejected} rejected',8.15)
    text(a,1,a.h-7,'Fixed paths failed for a missing meter check (13), a missing temperature check (6) or extra reads (4).',8.15,c=gray)

def equal_permissions(a):
    w=a.w
    text(a,1,25,'Batch outcomes vs. sequential retrieval',8.4,bold=True)
    text(a,244,25,'Policy',8.25,bold=True)
    text(a,365,25,'Reads',8.15,'center',True)
    text(a,425,25,'Rounds',8.15,'center',True)
    line(a,0,34,222,34,rule)
    line(a,242,34,w,34,rule)
    for j,(label,n) in enumerate([('Answers matched',120),('Paths accepted',matched)]):
        yy=46+18*j
        text(a,1,yy,label,8.2)
        rect(a,82,yy-4.7,96,9.4,'#DDE6EB')
        rect(a,82,yy-4.7,96*n/120,9.4,teal if j==0 else blue,1)
        text(a,222,yy,f'{n}/120',8.4,'right',True)
        text(a,244,yy,['Sequential','Batch'][j],8.2)
        for k,x in enumerate((365,425)):text(a,x,yy,str(totals[j+k*2]),8.4,'center',True)
    line(a,0,75,222,75,rule)
    line(a,242,75,w,75,rule)
    text(a,1,86,'17 batch paths failed verification.',8.15,c=gray)
    text(a,244,86,'One round trip per batch is assumed.',8.15,c=gray)

def draw():
    fig=plt.figure(figsize=(165/25.4,172/25.4),dpi=300)
    gs=fig.add_gridspec(3,2,left=.014,right=.986,top=.987,bottom=.013,
        height_ratios=[180,180,92],width_ratios=[156,288],hspace=.069,wspace=.048)
    rate(panel(fig,gs[0,0],'a','Calculated heat rates'))
    residual(panel(fig,gs[0,1],'b','Heat balance residual, B = H − Q − P'))
    matrix(panel(fig,gs[1,:],'c','Sequential and fixed retrieval with known targets'))
    equal_permissions(panel(fig,gs[2,:],'d','Sequential and batch retrieval with equal follow-up permissions'))
    save(fig)
if __name__=='__main__':draw()
