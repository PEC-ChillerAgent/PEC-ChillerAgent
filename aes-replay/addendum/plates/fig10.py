"""Reproduce Figure 10 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, re, math, os
from decimal import Decimal as D
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path as Vector
from matplotlib.patches import PathPatch, Rectangle, Circle
from matplotlib.colors import LinearSegmentedColormap, to_hex

STEM='Fig10'
mpl.rcParams.update({
    'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
    'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,'xtick.labelsize':8,
    'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':.6,'lines.linewidth':1.1,
    'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'Fig10B_ocean',
    'savefig.dpi':600,'savefig.bbox':None,'figure.facecolor':'white','axes.facecolor':'white'
})

def read(file):
    return list(csv.DictReader((DATA/(file+'.csv')).read_text(encoding='utf-8-sig').splitlines()))
def one(rows,**where):
    sel=[r for r in rows if all(r[k]==v for k,v in where.items())]
    assert len(sel)==1,where
    return sel[0]

training=['Standard','Hard cases','Bilingual','Both']
models=['prior','hardCE','hardKD','teacher']
# Order by decreasing all-five rate in the Hard KD transfer results.
groups=['dual','fields','amendment','cycle']
names=['Two sign-offs','Form fields','Correction','Repeated cycles']
keys=['base','prerequisite_only','target_only','both']
primary=[]
for panel_name in ('reference','transfer'):
    contrasts=read(panel_name+'/primary')
    for setting,prefix in zip(training,['','hard','pair','hardPair']):
        matched=one(contrasts,lang='zh',arm=prefix+'KD',control=prefix+'CE')
        primary.append(dict(setting=setting,panel=panel_name,**matched))
assert len(primary)==8 and all(r['lang']=='zh' and D(r['holm'])==1 and r['passes']=='0' for r in primary)
for row in primary:
    assert D(row['delta_pp'])==sum(int(x) for x in row['delta_by_seed'].split('/'))*D(100)/160
    assert D(row['low'])<0<D(row['high'])
estimates=[[tuple(float(r[k]) for k in ['delta_pp','low','high']) for r in
           [one(primary,setting=setting,panel=panel) for setting in training]]
           for panel in ['reference','transfer']]
assert estimates[1][1]==(5,-1.25,11.25) and estimates[0][1][0]==-1.25
assert D(one(read('template_tests'),panel='transfer',lang='zh',model='hardKD',control='hardCE',metric='dual')['block_sign_p_unadjusted'])==D('.25')
decisions=read('transfer/decisions')
gates=[]
for arm in ['hardCE','hardKD']:
    rows=[r for r in decisions if r['method'].startswith(arm+'_') and r['lang']=='zh']
    assert len(set((r['method'],r['family']) for r in rows))==len(rows)==160
    gates.append(dict(arm=arm,confirmed_open=str(sum(r['yes']=='0' for r in rows)),total=str(len(rows))))
assert len(gates)==2 and all(r['confirmed_open']==r['total']=='160' for r in gates)
swap=read('component_swaps')
pairs=[[D(one(swap,metric=m,panel='transfer',lang='zh',change_from='hardCE',change_to='hardKD')[k])
        for m in ['dual','full']] for k in keys]
assert (pairs[3][0]-pairs[0][0])*100/32==5
assert pairs[1][0]==pairs[0][0] and pairs[2][0]==pairs[3][0]
constructions=read('templates')
bygroup=[[one(constructions,panel='transfer',language='zh',arm=m,block=g) for m in models] for g in groups]
assert all(int(r['n'])==8 and 0<=D(r['full'])<=D(r['both'])<=8 for row in bygroup for r in row)
for method,combination in [(1,0),(2,3)]:
    assert [sum(D(row[method][e]) for row in bygroup) for e in ('both','full')]==pairs[combination]
    assert D(bygroup[-1][method]['full'])==0 and int(bygroup[-1][method]['incomplete'])==8
flows=[]
for row in bygroup:
    r=row[2]
    all_five,dual,n=D(r['full']),D(r['both']),D(r['n'])
    flows.append([all_five,dual-all_five,n-dual])
totals=[sum(values) for values in zip(*flows)]
assert all(sum(values)==8 and min(values)>=0 for values in flows)
assert sum(totals)==32 and totals[0]==pairs[3][1] and sum(totals[:2])==pairs[3][0]
assert flows[-1]==[0,6,2]
assert totals==list(map(D,['15.6','6.8','9.6']))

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
def number(x,sign=False):
    raw=('{:+.3f}' if sign else '{:.3f}').format(x).replace('-','−')
    return raw[:-1] if raw.endswith('0') else raw
def forest(a):
    w=a.w;top=32;bottom=top+66
    step=(bottom-top)/4
    rect(a,0,top+step,w,step,'#F7F4EB')
    text(a,3,24,'Training',8.4,bold=True)
    for i,name in enumerate(training):
        text(a,3,top+(i+.5)*step,name,8.35,bold=(i==1))
    line(a,0,top,w,top)
    for k,(setname,col) in enumerate([('Reference',blue),('Transfer',red)]):
        shift=54+k*201
        x=lambda v:shift+43+v*3.5
        mark(a,shift+9,24,col,k==1,k==0)
        text(a,shift+15,24,setname,8.55,bold=True,c=col)
        text(a,shift+139,24,'Estimate [95% interval]',8.2,'center',True,gray)
        for t in [-10,-5,0,5,10]:
            tx=x(t)
            line(a,tx,top,tx,bottom,gray if t==0 else '#DEE3E8',.74 if t==0 else .45,
                 (0,(2.9,2)) if t==0 else '-')
            line(a,tx,bottom,tx,bottom+2.15,gray)
            text(a,tx,bottom+8,('+' if t>0 else '')+str(t).replace('-','−'),8,'center',c=gray)
        line(a,x(-12),bottom,x(12),bottom,gray)
        for i,(v,lo,hi) in enumerate(estimates[k]):
            cy=top+(i+.5)*step
            line(a,x(lo),cy,x(hi),cy,col,1.15)
            for edge in (lo,hi):line(a,x(edge),cy-2.25,x(edge),cy+2.25,col,.9)
            mark(a,x(v),cy,col,k==1,k==0)
            text(a,shift+119,cy,number(v,True),8.2,'right',i==1,col)
            text(a,shift+125,cy,'['+number(lo)+', '+number(hi)+']',8.15,'left',i==1,col if i==1 else ink)
    text(a,3,a.h-5,'Both sets use the same 32 task families.',8.2,c=gray)
    text(a,w-2,a.h-5,'All eight Holm-adjusted p values = 1.000',8.2,'right',True,gray)

def replay(a):
    w=a.w
    text(a,w/2,24,'Hard-case transfer, families passing out of 32',8.15,'center',c=gray)
    text(a,2,39,'Target / gate',8.1,bold=True)
    xl=58; xr=w-71
    x=lambda v:xl+(xr-xl)*float(v)/32
    for v in range(0,33,8):
        text(a,x(v),39,str(v),8.1,'center',c=gray)
        line(a,x(v),47,x(v),110,rule,.5)
    mark(a,w-60,39,blue)
    mark(a,w-32,39,teal,True,True)
    text(a,w-55,39,'Dual',8.05,bold=True,c=blue)
    text(a,w-27,39,'All five',8.05,bold=True,c=teal)
    line(a,0,47,w,47)
    for i,(lab,(dual,full)) in enumerate(zip(['CE / CE','CE / KD','KD / CE','KD / KD'],pairs)):
        cy=55+i*15.75
        text(a,3,cy,lab,8.2)
        line(a,x(full),cy,x(dual),cy,'#788797',1.25)
        mark(a,x(dual),cy,blue);mark(a,x(full),cy,teal,True,True)
        text(a,w-47,cy,format(dual,'.1f'),8.3,'center',False,blue)
        text(a,w-16,cy,format(full,'.1f'),8.3,'center',False,teal)
        if i==1:line(a,0,cy+7.75,w,cy+7.75,rule,.52,(0,(1.5,1.5)))
    line(a,0,110,w,110)
    text(a,w/2,121,'Each gate admitted 160/160 confirmed events.',8.05,'center',c=gray)
def heat(a):
    w=a.w
    text(a,w/2,24,'Chinese transfer, families passing out of 8',8.15,'center',c=gray)
    x0=67;step=(w-x0)/4
    for i,model in enumerate(['Prior 8B','Hard CE','Hard KD','Teacher']):
        text(a,x0+step*(i+.5),39,model,8.12,'center',True)
    line(a,0,47,w,47)
    cmap=LinearSegmentedColormap.from_list('ocean',['#EDF3F6','#B6E2DB','#81C1C8','#276B88','#103B5B'])
    for i,s in enumerate(names):
        cy=55+i*15.75
        text(a,1,cy,s,8.15,bold=(i==3),c=red if i==3 else ink)
        for j,r in enumerate(bygroup[i]):
            v=float(r['full'])
            rect(a,x0+step*j+.35,cy-7.52,step-.7,15.05,to_hex(cmap(v/8.)))
            text(a,x0+step*(j+.5),cy,format(v,'.1f'),8.45,'center',i==3 and j in (1,2),
                 white if v>5 else ink)
    line(a,0,110,w,110)
    text(a,w/2,121,'Hard CE and Hard KD are means over five seeds.',8.05,'center',c=gray)

def band(a,x0,y0,x1,y1,depth,color):
    mid=(x1-x0)*.45
    p=Vector([(x0,y0),(x0+mid,y0),(x1-mid,y1),(x1,y1),
              (x1,y1+depth),(x1-mid,y1+depth),(x0+mid,y0+depth),(x0,y0+depth),(x0,y0)],
              [Vector.MOVETO,Vector.CURVE4,Vector.CURVE4,Vector.CURVE4,Vector.LINETO,
               Vector.CURVE4,Vector.CURVE4,Vector.CURVE4,Vector.CLOSEPOLY])
    a.add_patch(PathPatch(p,facecolor=color,lw=0,edgecolor='none',alpha=.53,zorder=2))
def sankey(a):
    # Constant width scale at both ends. No minimum ribbon inflation.
    top=48;bottom=a.h-28;gap=6;scale=(bottom-top-3*gap)/32
    left=70;right=187;node=8
    y0=[top+i*(8*scale+gap) for i in range(4)]
    y1=[top+sum(map(float,totals[:i]))*scale+gap*1.5*i for i in range(3)]
    ptr=y1.copy()
    for i,values in enumerate(flows):
        src=y0[i]
        for j,count in enumerate(values):
            if count:
                h=float(count)*scale
                band(a,left+node,src,right,ptr[j],h,ocean[i])
                ptr[j]+=h;src+=h
        assert abs(src-y0[i]-8*scale)<1e-7
    assert all(abs(v-y1[i]-float(totals[i])*scale)<1e-7 for i,v in enumerate(ptr))
    text(a,2,33,'Construction',8.4,bold=True)
    text(a,130,33,'8 families each',8.3,'center',c=gray)
    text(a,right+node+6,33,'Outcome',8.4,bold=True)

    line(a,0,43,257,43)
    for i,name in enumerate(names):
        rect(a,left,y0[i],node,8*scale,ocean[i],4)
        text(a,left-5,y0[i]+4*scale,name,8.1,'right',i==3,teal if i==3 else ink)
    x0=267;stride=(a.w-x0)/4
    for i,name in enumerate(['Two\nsign-offs','Form\nfields','Correction','Repeated\ncycles']):
        text(a,x0+stride*(i+.5),31,name,8.1,'center',True)
    line(a,x0,43,a.w,43)
    for i,(name,start,total) in enumerate(zip(['All five','Dual only','Dual failed'],y1,totals)):
        h=float(total)*scale;cy=start+h/2
        rect(a,right,start,node,h,['#16405D','#277D8F','#65AA9C'][i],4)
        text(a,right+node+6,cy-5.5,name,8.4,bold=True)
        text(a,right+node+6,cy+6,f'{total:.1f} / 32',8.6,c=gray)
        if i>0:line(a,x0,start-gap*.75,a.w,start-gap*.75,rule,.48,(0,(2,1.5)))
        for j,color in enumerate(ocean):
            cx=x0+stride*(j+.5)
            size=float(flows[j][i])
            if size:
                a.add_patch(Circle((cx-10,cy),9.0*math.sqrt(size/8),fc=color,ec='none',lw=0,zorder=2))
            text(a,cx+7,cy,f'{size:.1f}',8.45,'center',j==3,ink)
    line(a,x0,bottom,a.w,bottom)
    text(a,2,a.h-11,'Ribbon width and circle area give mean counts over five seeds.',8.15,c=gray)
    text(a,a.w-2,a.h-11,'Repeated cycles   6.0 dual passes, 0.0 all five.',8.05,'right',c=gray)

def draw():
    fig=plt.figure(figsize=(165/25.4,168/25.4),dpi=300)
    gs=fig.add_gridspec(3,2,left=.014,right=.986,top=.987,bottom=.013,
                        height_ratios=[126,128,190],width_ratios=[204,240],hspace=.064,wspace=.048)
    forest(panel(fig,gs[0,:],'a','Chinese dual-wording pass rates, KD − CE (percentage points)'))
    replay(panel(fig,gs[1,0],'b','Offline component swaps'))
    heat(panel(fig,gs[1,1],'c','All five requests by construction'))
    sankey(panel(fig,gs[2,:],'d','Hard KD outcomes on the Chinese transfer set'))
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
if __name__=='__main__':
    draw()
