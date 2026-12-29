"""Reproduce Figure 8 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, re, math, os
from decimal import Decimal as D
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt

from matplotlib.patches import Rectangle

STEM='Fig08'
mpl.rcParams.update({
    'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
    'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,'xtick.labelsize':8,
    'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':.6,'lines.linewidth':1.1,
    'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'Fig08_ocean',
    'savefig.dpi':600,'savefig.bbox':None,'figure.facecolor':'white','axes.facecolor':'white'
})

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

# Exact batch and sequential timings. The first single request stays outside the plots.
wall=read('reference/wall')
samples=read('reference/wall_samples')
cpu=read('reference/cpu_samples')
summaries=read('reference/cpu_summary')
jobs={};throughput={};review=[]
for m in ['small','large','hybrid']:
    sel=one(wall,model=m)
    singles=[one(samples,model=m,index=str(i),n='1') for i in range(1,11)]
    jobs[m]=[float(r['seconds']) for r in singles]
    assert math.isclose(median(jobs[m]),float(sel['p50_s']))
    if m=='hybrid':
        review=[int(r['index']) for r in singles if r['review']=='1']
        assert review==[1,7] and not sel['batch_jobs_min']
        assert max(jobs[m])<55
    else:
        batch=one(samples,model=m,index='11',n='10')
        assert float(batch['seconds'])==float(sel['batch_s']) and int(sel['batch_label_changes'])==0
        throughput[m]=[600/sum(jobs[m]),600/float(batch['seconds'])]
        assert all(math.isclose(rate,float(sel[key])) for rate,key in zip(throughput[m],['steady_jobs_min','batch_jobs_min']))

tests=['feedback_unchecked','feedback_verified','fixed_verified','valid_verify','invalid_verify']
rates={};med={};sizes={}
for k in tests:
    stats=one(summaries,test=k)
    reps=[one(cpu,rep=str(i),name=k) for i in range(1,32)]
    assert len(reps)==int(stats['repeats'])==31
    sizes[k]=int(stats['cases'])
    assert all(int(r['n'])==sizes[k] for r in reps)
    rates[k]=[D(r['total_ns'])/D(r['n'])/1000 for r in reps]
    med[k]=median(rates[k]);assert abs(med[k]-D(stats['median_us']))<=D('.00005')
assert list(sizes.values())==[120,120,120,120,807]

def median_label(k):
    # Follow the manuscript's half-up rule at 20.725 microseconds.
    from decimal import ROUND_HALF_UP
    return str(med[k].quantize(D('0.01'),rounding=ROUND_HALF_UP))
assert [median_label(k) for k in tests]==['10.15','20.73','22.02','9.29','4.17']
def ylabel(a,x,y,name):
    a.text(x,y,name,ha='center',va='center',rotation=90,rotation_mode="anchor",fontsize=8.4,color=ink)
def vertical(a,title,top,bottom,left,right,high,step):
    Y=lambda t:bottom-(bottom-top)*float(t)/high
    for v in range(0,high+1,step):
        y=Y(v);line(a,left-2,y,right,y,rule if v else gray,.52)
        text(a,left-5,y,str(v),8.1,'right')
    line(a,left,top,left,bottom,gray,.7)
    ylabel(a,5,(top+bottom)/2,title)
    return Y
def mark_timing(a,x,y,i):
    shape=['o','s','^'][i];clr=[blue,teal,red][i]
    a.plot(x,y,marker=shape,ms=5 if i!=2 else 5.3,mfc=clr if i!=2 else white,mec=white if i!=2 else clr,mew=.55 if i!=2 else .96,ls='none',zorder=6)
def latency(a):
    w,h=a.w,a.h
    for i,(x,label) in enumerate([(8,'8B'),(51,'14B'),(100,'Review if unknown')]):
        mark_timing(a,x,25,i)
        text(a,x+7,25,label,8.1)
    left=31;right=w-2;bottom=h-49
    step=(right-left)/10.0
    X=lambda j:left+step*(j-.5)
    Y=vertical(a,'Latency (s)',39,bottom,left,right,60,15)
    for j in range(1,11):
        x=X(j)
        if j in review:
            q=jobs['hybrid'][j-1]
            rect(a,x-step*.47,39,step*.94,bottom-39,'#FAF2E9')
            line(a,x+5.5,Y(jobs['small'][j-1]),x+5.5,Y(q),red,.75,(0,(2,1.3)))
            line(a,x-5.5,Y(jobs['small'][j-1]),x+5.5,Y(jobs['small'][j-1]),red,.75,(0,(2,1.3)))
            text(a,x+11.4,Y(q),f'{q:.2f} s',8.0,'left',True,red)
        line(a,x,bottom,x,bottom+2.7,gray)
        text(a,x,bottom+9,str(j),8.15,'center')
        for i,m in enumerate(['small','large','hybrid']):
            mark_timing(a,x+(i-1)*5.5,Y(jobs[m][j-1]),i)
    text(a,(left+right)/2,bottom+23,'Request after the first order',8.35,'center')
    line(a,0,h-18,w,h-18)
    text(a,2,h-7,'Median (s)',8.15,bold=True)
    for j,(tag,m,x) in enumerate([('8B','small',55),('14B','large',113),('Review','hybrid',177)]):
        text(a,x,h-7,f'{tag}  {median(jobs[m]):.2f}',8.05,c=[blue,teal,red][j],bold=True)

def speed(a):
    w,h=a.w,a.h
    colors=[blue,teal]
    for j,(x,label) in enumerate([(3,'Sequential'),(82,'Batch of 10')]):
        rect(a,x,21.5,9,6.5,colors[j])
        text(a,x+13,25,label,8.1)
    left=26;right=w-28;bottom=h-49;top=39
    X=lambda v:left+(right-left)*v/30
    for n in (0,10,20,30):
        x=X(n)
        line(a,x,top,x,bottom,gray if n==0 else rule,.6)
        line(a,x,bottom,x,bottom+2.7,gray)
        text(a,x,bottom+9,str(n),8.15,'center')
    line(a,left,bottom,right,bottom,gray,.7)
    line(a,0,(top+bottom)/2,w,(top+bottom)/2,rule,.5,(0,(1.5,2)))
    for j,m in enumerate(['small','large']):
        y=top+(bottom-top)*(.25+j*.5)
        text(a,left-6,y,['8B','14B'][j],8.4,'right',True)
        for i,n in enumerate(throughput[m]):
            yy=y-8.2+i*16.4
            rect(a,left,yy-5.3,X(n)-left,10.6,colors[i],3)
            text(a,w-1,yy,f'{n:.2f}',8.25,'right',True,colors[i])
    text(a,(left+right)/2,bottom+23,'Throughput (orders/min)',8.35,'center')
    line(a,0,h-18,w,h-18)
    text(a,w/2,h-7,'One batch run per model',8.1,'center',False,gray)

def swarm(vals,Y):
    # Declutter the repeated time measurements horizontally only.
    positions=[]
    for val in sorted(vals):
        y=Y(val)
        for dx in [0]+[m*x*.25 for x in range(1,180) for m in (1,-1)]:
            if all((x0-dx)**2+(y-y0)**2>=3.12**2 for (x0,y0) in positions):break
        else:raise ArithmeticError('Cannot pack observations')
        positions.append((dx,y))
    assert len(positions)==31
    return positions

def cpuplot(a,verify=False):
    w,h=a.w,a.h
    indices=[3,4] if verify else [0,1,2]
    labels=['Sequential\nunchecked','Sequential\nverified','Fixed\nverified','Valid\nn = 120','Corrupted\nn = 807']
    colors=[gray,blue,teal,blue,red]
    top=39;bottom=h-53;left=28;right=w-1;step=(right-left)/len(indices)
    text(a,1,25,'31 runs per set' if verify else '31 runs of 120 tasks',8.05,c=gray)
    line(a,w-59,25,w-42,25,ink,1.1)
    text(a,w-38,25,'Median',8.1)
    Y=vertical(a,'CPU time (μs/item)',top,bottom,left,right,18 if verify else 36,3 if verify else 6)
    for j,i in enumerate(indices):
        key=tests[i];x=left+(j+.5)*step
        slots=swarm(rates[key],Y)
        assert max(abs(dx) for dx,y in slots)<step/2-2
        for dx,y in slots:
            a.plot(x+dx,y,marker='o',ms=2.8,mfc=colors[i],mec=white,mew=.24,ls='none',zorder=4)
        line(a,x-step*.38,Y(med[key]),x+step*.38,Y(med[key]),ink,1.08,z=5)
        line(a,x,bottom,x,bottom+2.5,gray)
        text(a,x,bottom+15,labels[i],8.2,'center')
        text(a,x,h-8,median_label(key),8.85,'center',True,colors[i])
    line(a,0,h-19,w,h-19)
    text(a,1,h-8,'Median',8.0,bold=True,c=gray)

def draw():
    fig=plt.figure(figsize=(165/25.4,154/25.4),dpi=300)
    gs=fig.add_gridspec(2,2,left=.014,right=.986,top=.986,bottom=.014,
                        height_ratios=[1,1.07],width_ratios=[260,184],hspace=.075,wspace=.055)
    latency(panel(fig,gs[0,0],'a','Local latency per request'))
    speed(panel(fig,gs[0,1],'b','Local throughput'))
    cpuplot(panel(fig,gs[1,0],'c','Retrieval with and without verification'))
    cpuplot(panel(fig,gs[1,1],'d','Verification alone'),True)
    save(fig)
if __name__=='__main__':draw()
