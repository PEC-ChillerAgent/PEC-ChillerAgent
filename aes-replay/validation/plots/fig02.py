"""Reproduce Figure 2 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, json
from statistics import mean
"""Shared vector primitives for the method and verification figures."""
import matplotlib as mpl
from pathlib import Path
import math, re
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import patches as mp

from matplotlib.lines import Line2D

mpl.rcParams.update({'savefig.dpi':600, 'savefig.bbox':None,'svg.hashsalt':'N24-reference','font.family':'serif',
    'font.serif':['Times New Roman','Liberation Serif','DejaVu Serif'],
    'text.hinting':'none','pdf.fonttype':42,'svg.fonttype':'none','lines.solid_capstyle':'round'})
I='#161D2B'; K='#243044'; W='#FFFFFF'; S='#586679'; N='none'
B='#2048AF'; PB='#E0ECFF'; V='#6640B0'; PV='#EDE7FD'; T='#006E76'; PT='#CDEEF0'
R='#B53226'; PR='#FBE4DC'; Y='#FFF1AA'; A='#934B0F'; PY='#FCE1BF'
light='#F4F8FC'; edge='#8E9BB2'; L='#C6D0DE'; neat='#566B86'
width=165*72/25.4
def start(h):
    global fig,ax,level,height,panels
    height=h;panels=[];level=1
    fig=plt.figure(figsize=(165/25.4,h/72),dpi=300,facecolor=W)
    ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,width),ylim=(height,0));ax.set_axis_off()
def z():
    global level
    level+=1
    return level
def text(x,y,s,fs=9,col=I,b=False,ha='center',it=False,font=None,**kw):
    return ax.text(x,y,s,fontsize=fs,color=col,weight='bold' if b else 'normal',style='italic' if it else 'normal',ha=ha,va='center',linespacing=1.24,fontfamily=font or 'serif',zorder=z(),**kw)
def box(x,y,w,h,fc=W,ec=I,lw=.65,r=0,dash=None):
    p=mp.FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size='+str(r),fc=fc,ec=ec,lw=lw,linestyle=(0,dash) if dash else '-',zorder=z())
    ax.add_patch(p)
def oval(x,y,rx,ry,fc,ec=I,lw=.65):
    ax.add_patch(mp.Ellipse((x,y),2*rx,2*ry,fc=fc,ec=ec,lw=lw,zorder=z()))
def circ(x,y,r,fc,ec=I,lw=.65):oval(x,y,r,r,fc,ec,lw)
def poly(pts,fc,ec=I,lw=.65):
    ax.add_patch(mp.Polygon(pts,closed=True,fc=fc,ec=ec,lw=lw,joinstyle='round',zorder=z()))
def line(pts,c=I,w=.8,dash=None):
    ax.add_line(Line2D(*zip(*pts),color=c,lw=w,linestyle=(0,dash) if dash else '-',zorder=z(),solid_joinstyle='round'))
def arr(pts,c=I,w=.82,dash=None,d=4.1):
    (a,b),(x,y)=pts[-2:]
    l=math.hypot(x-a,y-b);u=(x-a)/l;v=(y-b)/l
    line([*pts[:-1],(x-u*d*.79,y-v*d*.79)],c,w,dash)
    poly([(x,y),(x-d*u+v*d*.43,y-d*v-u*d*.43),(x-d*u*.8,y-d*v*.8),(x-d*u-v*d*.43,y-d*v+u*d*.43)],c,N,0)
def right(x,y,x1,c=I,d=4.1):arr([(x,y),(x1,y)],c,d=d)
def panel(label,title,x,y,w,h,fc=light,ec=I,rd=3,extra=''):
    panels.append([label,x,y,w,h])
    text(x+1,y-8,'('+label+') '+title,10.6,I,False,'left')
    if extra:text(x+w-2,y-8,extra,8.4,S,False,'right',True)
    box(x,y,w,h,fc,ec,.72,rd)
def chip(x,y,w,h,label,fc,ec=I,col=I,fs=9.0,r=1.7,b=False):
    box(x-w/2,y-h/2,w,h,fc,ec,.62,r)
    text(x,y,label,fs,col,b)
def check(x,y,c=T,scale=1):
    line([(x-3.5*scale,y),(x-1*scale,y+2.6*scale),(x+3.8*scale,y-3.2*scale)],c,1.25*scale)
def cross(x,y,col=R,k=3):
    for s in [-1,1]:line([(x-k,y+s*k),(x+k,y-s*k)],col,1.25)
def slab(x,y,w,h,offset,fc,top,side,ec=K):
    poly([(x,y),(x+offset,y-offset),(x+w+offset,y-offset),(x+w,y)],top,ec,.58)
    poly([(x+w,y),(x+w+offset,y-offset),(x+w+offset,y-offset+h),(x+w,y+h)],side,ec,.58)
    box(x,y,w,h,fc,ec,.58)
def hx(x,y):
    # Shell, inlet and outlet pipes, tube bundle and cross section.
    line([(x-24,y+6),(x-24,y+12),(x-12,y+12),(x-12,y+7)],K,4)
    line([(x-24,y+6),(x-24,y+12),(x-12,y+12),(x-12,y+7)],'#55BDD3',2.6)
    line([(x+6,y-6),(x+6,y-13),(x+18,y-13),(x+18,y-10)],K,4)
    line([(x+6,y-6),(x+6,y-13),(x+18,y-13),(x+18,y-10)],'#F49863',2.6)
    oval(x-17,y,5.5,9.7,'#7B9FC5')
    box(x-17,y-9.7,34,19.4,'#C9E0F3',N,0)
    line([(x-17,y-9.7),(x+17,y-9.7)],I,.72);line([(x-17,y+9.7),(x+17,y+9.7)],I,.72)
    box(x-15.5,y-6.7,29,13.4,W,neat,.5)
    for j,col in enumerate(['#D4543C','#DE7F41','#CB9257','#448CB0','#365BBD']):line([(x-15,y-5+j*2.5),(x+14,y-5+j*2.5)],col,1.38)
    for i in range(4):
        box(x-11+6*i,y+(-6.6 if i%2==0 else -2.7),1.6,9.3,'#DDE5F2',K,.45)
    oval(x+17,y,6,9.7,'#87ABC8')
    oval(x+17,y,4.6,8.2,'#F8FBFF')
    for j,k in [(0,-5.6),(0,-2.7),(0,.2),(0,3.1),(0,6),(-2.5,-3.5),(-2.5,0),(-2.5,3.5),(2.5,-3.5),(2.5,0),(2.5,3.5)]:
        oval(x+17+j,y+k,.83,1.02,'#3B6790',N)
def meter(x,y):
    slab(x-14,y-11,25,25,4,'#E7F0FF','#C8DDF4','#90B4D3')
    box(x-11.2,y-8.5,19.4,12,W,K,.54,1)
    for i in range(9):
        th=(18+18*i)*math.pi/180
        line([(x-1.5+u*math.cos(th),y+1-u*math.sin(th)) for u in [6,7.3]],K,.68)
    circ(x-1.5,y+.4,1,I)
    line([(x-1.5,y+.4),(x+2.1,y-4.5)],B,1.15)
    for i in range(3):circ(x-8.6+7*i,y+8.5,1.48,[B,T,R][i],K,.44)
def clock(x,y,fc=PB,ec=B,k=1):
    circ(x,y,11*k,fc,ec,.8)
    for a in range(12):
        th=a*math.pi/6
        line([(x+i*k*math.cos(th),y+i*k*math.sin(th)) for i in [8.25,9.5]],ec,.65)
    line([(x,y-6*k),(x,y),(x+4.5*k,y+2.5*k)],I,1.1)
    circ(x,y,1,I,N)
def window(x,y):
    # Illustrative interval relation only. No quantitative time axis.
    for yy in (y-7,y+7):
        line([(x-24,yy),(x+24,yy)],S,.68)
        for t in range(-24,25,6):line([(x+t,yy-2),(x+t,yy+2)],edge,.62)
    for xx,yy,fc,ec in [(x-20,y-7,'#A5E0E3',T),(x-6,y+7,'#FFCCB3',R)]:
        box(xx,yy-3.2,27,6.4,fc,ec,.68,.4)
        for u in (xx,xx+27):line([(u,yy-5),(u,yy+5)],ec,.83)
    for xx in (x-6,x+7):line([(xx,y-3.5),(xx,y+3.5)],S,.55,(1.4,1.3))
def sheet(x,y,c=B,fc=PB):
    poly([(x-9,y-12),(x+3,y-12),(x+9,y-6),(x+9,y+12),(x-9,y+12)],fc,c,.75)
    poly([(x+3,y-12),(x+3,y-6),(x+9,y-6)],W,c,.73)
    for j in range(3):
        line([(x-6,y-3+4*j),(x+5-j,y-3+4*j)],c,.85)
def shield(x,y):
    poly([(x,y-12),(x+11,y-8),(x+10,y+3),(x+6,y+9),(x,y+13),(x-6,y+9),(x-10,y+3),(x-11,y-8)],PT,T,.93)
    check(x,y,T,1.6)
def release(tag):
    fig.canvas.draw()
    for t in ax.texts:
        r=t.get_window_extent()
        assert min(r.x0,r.y0)>0 and r.x1<fig.bbox.width and r.y1<fig.bbox.height,t
    dest=Path.cwd()/tag
    fig.savefig(dest.with_suffix('.pdf'),format='pdf',metadata={'CreationDate':None})
    fig.savefig(dest.with_suffix('.svg'),format='svg',metadata={'Date':None})
    svg=dest.with_suffix('.svg')
    s=re.sub(r'<!DOCTYPE svg[^>]+>\s*','',svg.read_text(encoding='utf8'))
    s=re.sub(r'<text style="([^"]*?)font-size: ([.0-9]+)px; ?',r'<text font-size="\2" style="\1',s)
    svg.write_text(re.sub(r' transform="rotate\(-?0 [^"]+\)"','',s),encoding='utf8')
    fig.savefig(dest.with_suffix('.png'),format='png',dpi=600)
    plt.close(fig)
    if panels:
        for row in panels:
            k,x,y,w,h=row
            for row2 in panels:
                l,X,Y,U,H=row2
                if k!=l:assert min(x+w,X+U)<=max(x,X) or min(y+h,Y+H)<=max(y,Y)

import sys
g=sys.modules[__name__]
def rows(p):
    with open(DATA/p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
design=json.loads((DATA/'study_design.json').read_text(encoding='utf-8-sig'))['training']
history=rows('plot_data/history.csv')
budget=rows('plot_data/training_budget.csv')
seeds=design['seeds']
assert (len(seeds),design['rank'],design['alpha'],design['epochs'])==(5,16,32,10)
assert int(design['layer'].split()[0])+1==36
assert design['kd_weight']==.35 and design['kd_temperature']==2
assert design['lora_parameter_count']==16*(12288+4096)==262144
assert design['paired_examples']/design['batch_pairs']==24
epochs=range(1,11)
series={}
for arm in ['CE','KD']:
    budgets=[r for r in budget if r['arm']==arm]
    assert len(budgets)==5 and all(int(r['updates'])==240 and int(r['params'])==262144 for r in budgets)
    rr=[r for r in history if r['arm']==arm]
    assert len(rr)==50 and {(int(r['seed']),int(r['epoch'])) for r in rr}=={(s,k) for s in seeds for k in epochs}
    for key in ['ce','accuracy']:
        values=[]
        for k in epochs:
            # Both panels use hard labels, including the KD condition.
            vals=[float(r[key])*(100 if key=='accuracy' else 1) for r in rr if int(r['epoch'])==k]
            values.append((min(vals),mean(vals),max(vals)))
        series[key,arm]=values

def tensor(x,y,cols,rows,cell,stroke,fill):
    # Matrix outlines are schematic and do not encode estimated weights.
    w=cols*cell;h=rows*cell
    slab(x-w/2,y-h/2,w,h,2.7,fill,W,fill,stroke)
    for i in range(1,cols):line([(x-w/2+i*cell,y-h/2),(x-w/2+i*cell,y+h/2)],stroke,.48)
    for j in range(1,rows):line([(x-w/2,y-h/2+j*cell),(x+w/2,y-h/2+j*cell)],stroke,.48)

def architecture():
    panel('a','Work-order decision adapter in transformer block 36',5,18,width-10,217,light,K,3,'Frozen backbone and prior adapter')
    # x and h come from the same frozen model pass.
    # Draw only the visible edges of the two rear layers.
    for j in [2,1]:
        x=22-j*2.8;y=40+j*3
        box(x,y,2.8,21,'#CEDBED',K,.55)
        box(x,y+21,40,3,'#CEDBED',K,.55)
        poly([(x+40,y+21),(x+43,y+18),(x+43,y+21),(x+40,y+24)],'#A8B5D3',K,.55)
    slab(22,40,40,24,3,'#EFF2FB',W,'#A8B5D3',K)
    text(42,47,'Prior 8B',9.1,I,True)
    text(42,58,'Frozen',8.1,K,False,it=True)
    box(32,77,236,15,'#E4F2F0','#93BBB8',.55,2)
    text(38,84.5,'Qwen3-8B + focused1186',8.5,'#075854',True,'left')
    line([(135,79.5),(135,89.5)],'#7DADA8',.6)
    text(201,84.5,'DeepSeek-assisted supervision',8.5,'#075854')
    right(66,53,101)
    tensor(136,54,9,1,6,edge,'#DCE5F2')
    text(136,37,'Residual  h',9.5,I,True)
    text(136,70,'4,096 features',8.6,S)
    right(169,53,268)
    text(219,42,'Frozen path',9.1,K,False,it=True)
    circ(279,53,10.7,W,K,.85)
    for p in [[(273,53),(285,53)],[(279,47),(279,59)]]:line(p,I,1)
    right(290,53,313)
    text(301,42,'h′',10.7,I,False,it=True)
    chip(346,53,65,37,'Norm and\nvocabulary\nprojection',PV,V,I,9.0,2.8)
    for y,n,label in [(40,5,'Target'),(76,3,'Prerequisite')]:
        x=421-4.1*n
        arr([(379,53),(387,53),(387,y),(x-3,y)])
        text(421,y-11,label,8.7,K,True)
        for j in range(n):box(x+j*8.2,y-4,8.2,8,PV,V,.68)
    text(421,89,'Class scores',8.3,S)
    box(13,97,287,75,'#E8F1FC','#839ECE',.68,2.4,(2.5,1.7))
    text(86,107,'Trainable update',9.4,B,True)
    text(203,107,'262,144 parameters',8.7,B,False,it=True)
    arr([(24,70),(24,128),(34,128)],B,.9)
    tensor(43,129,1,4,6,B,'#BFD7FB')
    text(43,153,'x',10.5,I,True,it=True)
    text(43,164,'12,288',8.3,S)
    right(51,128,70,B)
    tensor(97,129,8,2,5.4,B,'#CEE4FA')
    text(97,151,'A',10.1,I,True,it=True)
    text(97,164,'16 × 12,288',8.3,K)
    right(125,128,141,B)
    tensor(151,129,1,3,4.6,B,'#86B4ED')
    text(151,151,'Ax',9,I,False,it=True)
    text(151,164,'Rank 16',8.3,S)
    right(161,128,181,B)
    tensor(196,129,2,6,4.7,B,'#CEE4FA')
    text(196,151,'B',10.1,I,True,it=True)
    text(196,164,'4,096 × 16',8.3,K)
    right(208,128,230,B)
    chip(244,128,27,17,'× 2',W,B,B,9.7,2,True)
    arr([(258,128),(279,128),(279,64)],B,1.1)
    text(256,150,'Scale',8.7,K)
    text(256,162,'32 / 16',8.4,S)
    box(311,103,142,69,'#F2EEFA','#A49ACC',.64,2.4,(2.5,1.7))
    text(382,115,'Updated residual',9.3,V,True)
    text(382,133,'h′ = h + 2BAx',12,I,False,it=True)
    text(382,154,'Only A and B change\nduring fitting.',8.8,K)
    # Supervision is training-only and does not connect to the inference path.
    line([(13,181),(453,181)],edge,.6)
    text(19,193,'Decision training only',9.3,V,True,'left')
    chip(62,214,88,23,'Qwen3-14B teacher',PV,V,V,8.8,2.5,True)
    arr([(106,214),(160,214)],V,.87,(2.5,1.9))
    text(133,203,'T = 2',8.7,V,False,it=True)
    chip(201,214,80,23,'Soft targets',W,V,K,9.1,2)
    arr([(241,214),(255,214),(255,222),(275,222)],V,.87,(2.5,1.9))
    text(282,194,'Training objective',9.3,K,True,'left')
    text(282,207,'CE    Hard labels only',8.9,I,False,'left')
    text(282,222,'KD    0.65 CE + 1.40 KL(q₂ ‖ p₂)',8.9,I,False,'left')

ink='#1B2028';gray='#455361';blue='#225286';red='#AF3937';rule='#CCD3D9'
def tt(x,y,s,fs=8.2,c=ink,b=False,ha='center',**kw):
    text(x,y,s,fs,c,b,ha,font='Arial',**kw)
def plot(x,letter,title,key):
    is_ce=key=='ce'
    w=(width-22)/2;yt=247
    box(x,yt,w,14,'#F0F1F3',N,0)
    tt(x+6,yt+7,letter,11,ink,True)
    tt(x+w/2+4,yt+7,title,9,ink,True)
    xl=x+33;xr=x+w-6;top=293;bot=412
    lo,hi=(0,.7) if is_ce else (75,100)
    xx=lambda k:xl+4+(k-1)*(xr-xl-8)/9
    yy=lambda v:bot-(v-lo)/(hi-lo)*(bot-top)
    ticks=[0,.1,.2,.3,.4,.5,.6,.7] if is_ce else [75,80,85,90,95,100]
    for v in ticks:
        line([(xl-2,yy(v)),(xr,yy(v))],rule,.5)
        tt(xl-5,yy(v),f'{v:.1f}' if is_ce else str(v),8.1,gray,ha='right')
    for k in epochs:
        line([(xx(k),bot),(xx(k),bot+2.7)],K,.6)
        tt(xx(k),bot+10,str(k),8.1,gray)
    line([(xl,top),(xl,bot),(xr,bot)],K,.78)
    tt(x+5,(bot+top)/2,'Cross-entropy' if is_ce else 'Accuracy (%)',8.5,K,rotation=90,rotation_mode='anchor')
    tt((xl+xr)/2,bot+24,'Epoch',8.5,K)
    for j,(arm,col) in enumerate([('CE',blue),('KD',red)]):
        a=x+32+91*j
        mark='o' if j==0 else 's'
        line([(a,276),(a+17,276)],col,1.25)
        g.ax.plot(a+8.5,276,marker=mark,ms=4.55,mfc=col,mec=W,mew=.55,ls='none',zorder=g.z())
        tt(a+22,276,'Supervised' if j==0 else 'Distilled',8.3,col,False,'left')
        lows,means,highs=zip(*series[key,arm])
        assert min(lows)>=lo and max(highs)<=hi
        g.ax.fill_between([xx(k) for k in epochs],[yy(v) for v in lows],[yy(v) for v in highs],
                          facecolor=col,alpha=.145,lw=0,zorder=g.z())
    for j,(arm,col) in enumerate([('CE',blue),('KD',red)]):
        vals=[yy(t[1]) for t in series[key,arm]]
        g.ax.plot([xx(k) for k in epochs],vals,color=col,marker='o' if j==0 else 's',ms=4.1,
                  mfc=col,mec=W,mew=.52,ls='-' if j==0 else (0,(4,1.7)),lw=1.18,zorder=g.z())
    tt(x+3,455,'Mean and range across five seeds',8.1,gray,False,'left')
if __name__=='__main__':
    start(464)
    architecture()
    plot(5,'b','Classification training cross-entropy','ce')
    plot(17+(width-22)/2,'c','Classification training accuracy','accuracy')
    # Fixed page with panels drawn in point coordinates. Check the regions
    # used for the two quantitative panels and the spanning architecture panel.
    if os.environ.get('PEC_ALIGNMENT'):
        import sys
        sys.path.insert(0,os.environ['PEC_ALIGNMENT'])
        from audit_panel_alignment import require_matplotlib_panel_alignment
        rects=[(5,1,width-10,234),(5,247,(width-22)/2,217),(17+(width-22)/2,247,(width-22)/2,217)]
        regions=[g.fig.add_axes([x/width,1-(y+h)/464,w/width,h/464],frameon=False)for x,y,w,h in rects]
        for ax in regions:ax.set_axis_off()
        require_matplotlib_panel_alignment(g.fig,axes=regions,row_groups=[['b','c']],panel_ids=['a','b','c'],json_out='Fig02.alignment.json',overlay_svg='Fig02.alignment.svg',strict=True)
        for ax in regions:ax.remove()
    release('Fig02')
