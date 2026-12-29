"""Reproduce Figure 7 using the frozen replay tables."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))
import csv, json
from art import start, release, text, line, right, circ, panel, chip, box, B, PB, V, PV, T, PT, R, PR, N, W, I, L, K, S, light, edge, width, check

def data(p):
    with open(DATA/p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def single(items,**query):
    r=[row for row in items if all(row[k]==v for k,v in query.items())]
    assert len(r)==1,query
    return r[0]
order=['clean','wrong_id','wrong_receipt','duplicate','missing','misquoted',
       'value_plus_one','wrong_unit','invented_number','wrong_intent']
labels=['Valid proposal','Wrong identifier','Altered receipt','Repeated read','Missing receipt',
        'Wrong path','Altered value','Wrong unit','Invented value','Hidden target mismatch']
cases=data('reference/verifier_summary.csv')
samples=data('plot_data/N24.csv')
seeds=json.loads((DATA/'study_design.json').read_text(encoding='utf-8-sig'))['training']['seeds']
assert seeds==[20261225,17,41,73,109]
traces=[[single(samples,method=arm+'_'+str(seed)) for seed in seeds] for arm in ['hardCE','hardKD']]
for row in traces:
    for r in row:
        assert r['goal']=='B' and r['verdict']=='accept'
        assert (r['action'],r['path'],int(r['ok'])) in [('B','CPM',1),('H','C',0)]
assert [sum(int(r['ok']) for r in line_) for line_ in traces]==[4,3]
assert [line_[0]['path'] for line_ in traces]==['CPM','C']
heat=single(data('plot_data/tool_bank.csv'),record='S20',mode='feedback',goal='H')
assert heat['case_value']=='236.0 kW' and heat['path']=='C'
columns=['n','accepted_verdict','accepted_no_version','accepted_no_content']
tests=[[int(single(cases,test=name)[k]) for k in columns] for name in order]
totals=list(map(sum,zip(*tests[1:-1])))
assert totals==[807,0,120,207] and tests[0]==tests[-1]==[120]*4
assert all(all(x in (0,r[0]) for x in r[1:]) for r in tests)
gray='#455361';ink='#1B2028';blue='#225286';red='#AF3937';teal='#007465'
def txt(x,y,s,sz=8.5,c=ink,b=False,ha='center'):
    text(x,y,s,sz,c,b,ha,font='Arial')
def grid():
    box(5,5,width-10,14,'#F0F1F3',N,0)
    txt(12,12,'a',11,ink,True)
    txt(width/2,12,'Proposals accepted by the verifier',9,ink,True)
    txt(9,36,'Proposal type',8.7,ink,True,'left')
    for j,title in enumerate(['Full verifier','No identifier check','No content check']):
        txt(202+104*j,36,title,8.6,ink,True)
    line([(5,46),(width-5,46)],edge,.6)
    for i,(lab,row) in enumerate(zip(labels,tests)):
        y=55+i*14.1+(4 if i>=1 else 0)+(4 if i==9 else 0)
        highlight=i==9
        txt(9,y,lab,8.5,red if highlight else ink,highlight,'left')
        for j,n in enumerate(row[1:]):
            x=202+104*j
            fc='#153F60' if n and i in [0,9] else '#116F77' if n else '#EFF4F8'
            box(x-51.5,y-6.7,103,13.4,fc,N,0)
            txt(x,y,f'{n} / {row[0]}',8.4,W if n else gray,n!=0)
        if i in (0,8):line([(5,y+9.1),(width-5,y+9.1)],edge,.6)
    line([(5,200),(width-5,200)],edge,.68)
    txt(9,211,'Corrupted proposals',8.5,ink,True,'left')
    for j,n in enumerate(totals[1:]):txt(202+104*j,211,f'{n} / {totals[0]}',8.7,ink,True)
    txt(9,227,'The 807 corruptions exclude valid proposals and hidden target mismatches.',8.1,gray,False,'left')
def paths():
    panel('b','Two verified responses to the same request',5,256,width-10,196,light,K,3,'N24   /   Chinese wording B')
    text(16,270,'Requested quantity',9.3,I,True,'left')
    text(104,270,'B   Heat balance residual',9.3,B,True,'left')
    text(453,270,'The verifier cannot see the requested target.',8.5,S,False,'right',True)
    line([(13,281),(454,281)],edge,.58)
    for x,h in [(53,'Model · S1'),(132,'Selected target'),(241,'Read sequence'),(346,'Verifier'),(420,'Delivery')]:
        text(x,293,h,9.2,K,True)
    box(174,304,199,89,'#E9F0F7','#8FA5BE',.63,3,(2.2,1.8))
    for i,(arm,trace) in enumerate(zip(['Hard CE','Hard KD'],traces)):
        y=325+47*i
        good=trace[0]['action']=='B'
        chip(53,y,74,27,arm,PB if good else PV,B if good else V,I,9.3,2.4,True)
        right(90,y,100)
        chip(132,y,64,29,'B\nResidual' if good else 'H\nHeat rejection',W,T if good else R,T if good else R,8.85,2,True)
        right(164,y-4,185)
        if good:
            for j,code in enumerate('CPM'):
                x=196+44*j
                circ(x,y-4,9.7,W,T,.8)
                text(x,y-4,code,9.2,T,True)
                text(x,y+11,['Condenser','Meter','Check'][j],8.2,S)
                if j<2:right(x+10,y-4,x+34)
        else:
            circ(196,y-4,9.7,W,T,.8)
            text(196,y-4,'C',9.2,T,True)
            text(196,y+11,'Condenser',8.2,S)
            right(206,y-4,219)
            chip(260,y-4,75,18,heat['case_value'],W,edge,I,9.2,2,True)
            text(260,y+11,'Heat rejection',8.2,S)
        right(299,y-4,326)
        circ(346,y-6,7.5,PT,T,.73)
        check(346,y-6,T,1.05)
        text(346,y+10,'Accepted',8.5,T,True)
        right(373,y,387)
        text(420,y-6,'Correct deferral' if good else 'Wrong quantity',8.75,T if good else R,True)
        text(420,y+7,'Time mismatch' if good else heat['case_value'],8.6,K)
    line([(15,348),(454,348)],L,.5)
    line([(13,400),(454,400)],edge,.6)
    text(16,413,'Selected target by seed',9.1,K,True,'left')
    text(16,428,'B answers this order.',8.6,K,False,'left')
    text(16,440,'H answers a different question.',8.6,K,False,'left')
    for j in range(5):text(226+31*j,410,'S'+str(j+1),8.6,K,True)
    text(413,410,'Correct',8.7,K,True)
    for i,(arm,row) in enumerate(zip(['Hard CE','Hard KD'],traces)):
        y=424+15*i
        text(176,y,arm,8.7,I,True)
        for j,r in enumerate(row):
            success=r['ok']=='1'
            chip(226+31*j,y,27,13,r['action'],PT if success else PR,N,T if success else R,8.8,.6,True)
        text(413,y,str(sum(int(r['ok']) for r in row))+' / 5',9.0,I,True)
if __name__=='__main__':
    start(457)
    grid()
    paths()
    release('Fig07')
