"""Reproduce Figure 2 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, json
from statistics import mean
import art as g
from art import start, release, text, line, arr, right, circ, poly, panel, chip, slab, box, B, V, PV, N, W, I, K, S, light, edge, width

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
    panel('a','Low-rank adaptation in transformer block 36',5,18,width-10,217,light,K,3,'Qwen3-8B student')
    # x and h come from the same frozen model pass.
    # Draw only the visible edges of the two rear layers.
    for j in [2,1]:
        x=22-j*2.8;y=40+j*3
        box(x,y,2.8,21,'#CEDBED',K,.55)
        box(x,y+21,40,3,'#CEDBED',K,.55)
        poly([(x+40,y+21),(x+43,y+18),(x+43,y+21),(x+40,y+24)],'#A8B5D3',K,.55)
    slab(22,40,40,24,3,'#EFF2FB',W,'#A8B5D3',K)
    text(42,47,'8B',10.6,I,True)
    text(42,58,'+ prior',8.4,K)
    text(47,81,'Frozen',8.5,K,False,it=True)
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
    text(19,193,'Training only',9.3,V,True,'left')
    chip(62,214,88,23,'14B teacher',PV,V,V,9.3,2.5,True)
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
    tt(x+5,(bot+top)/2,'Cross-entropy' if is_ce else 'Accuracy (%)',8.5,K,rotation=90)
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
    plot(5,'b','Training cross-entropy','ce')
    plot(17+(width-22)/2,'c','Training accuracy','accuracy')
    release('Fig02')
