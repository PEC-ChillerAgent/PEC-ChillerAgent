"""Reproduce the N24 work-order example from its recorded decisions and read path."""
from pathlib import Path
import os
DATA = Path(os.environ.get('PEC_REPLAY_DATA', Path(__file__).resolve().parents[2]))

import csv
import json
from art import A, B, I, K, N, PB, PR, PT, PV, PY, R, S, T, V, W, Y, arr, box, chip, circ, clock, edge, hx, line, meter, neat, panel, poly, release, right, sheet, shield, start, text, width, window

def record(name, **fields):
    with (DATA / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        result, = (row for row in csv.DictReader(f) if all(row[k] == v for k, v in fields.items()))
    return result

orders = json.loads((DATA / 'inputs/reference_orders.json').read_text('utf-8-sig'))
order, = (x for x in orders if x['family'] == 'N24' and x['lang'] == 'zh')
assert [part.strip().split(' /')[0] for part in order['b_msg'].split('|')] == ['07:51 U24', '08:04 U24', '08:11 U99']
model = 'hardCE_20261225'
classification = record('reference/decisions', family='N24', lang='zh', method=model)
state = classification['state']
assert (classification['target'], classification['b'], classification['yes'], state) == ('B', 'B', '0', 'S20')
example = record('plot_data/N24', method=model)
assert (example['action'], example['path'], example['verdict'], example['ok']) == ('B', 'CPM', 'accept', '1')
assert record('reference/derived/retrieval', state=state, goal='B')['answer'] == 'window'
Hval = record('plot_data/tool_bank', record=state, mode='feedback', goal='H')['case_value']
# The three labels in panel d retain the displayed precision only.
water = dict(fc=61.087, ci=26.738, co=30.077)
assert round(995.586*4.184/3600*water['fc']*(water['co']-water['ci']), 1) == 236.0
assert Hval == '236.0 kW'

def detailed():
    start(397)
    x0=4.5;end=width-x0;mw=end-x0
    panel('a','Work order N24',x0,18,174,98,'#F7F9FC',K,2.8,'Chinese wording B')
    text(14,29,'Time',8.6,S,True,'left')
    text(48,29,'Unit',8.6,S,True,'left')
    text(81,29,'Requested quantity',8.6,S,True,'left')
    line([(12,36),(171,36)],edge,.53)
    for j,(t,u,goal) in enumerate([('07:51','U24','Cooling duty'),('08:04','U24','Heat balance residual'),('08:11','U99','Whole-unit COP')]):
        y=45+j*15
        if j==1:box(10,y-6.7,162,13.4,PB,N,0,1)
        for x,lab in [(14,t),(48,u),(81,goal)]:
            text(x,y,lab,8.8 if x!=81 else 8.5,B if j==1 else S,j==1,'left')
    line([(12,83),(171,83)],edge,.53)
    clock(24,99,PT,T,.89)
    text(40,94,'Event log',8.6,T,True,'left')
    text(40,105,'Timestamp source switched',8.6,I,False,'left')
    panel('b','Target and prerequisite decisions',192,18,end-192,98,'#F5F7FD',K,3,'Hard CE 8B  /  S1')
    for y,word,symbol,fc,tc in [(45,'Target\nselector','B',PV,V),(91,'Prerequisite\nclassifier','✓',PT,T)]:
        poly([(205,y-15),(260,y-12),(260,y+12),(205,y+15)],fc,tc,.72)
        text(232.5,y,word,9,I)
        right(260,y,274)
    for j,tar in enumerate(['Q','H','K','B','U']):
        xx=276+15*j
        box(xx,37,15,16,Y if tar=='B' else W,B if tar=='B' else neat,.72,0)
        text(xx+7.5,45,tar,9.4,B if tar=='B' else I,tar=='B',it=True)
    text(313.5,62,'Physical target',8.4,B)
    chip(313.5,91,75,21,'Confirmed',PT,T,T,9.1,1.5,True)
    for y,to in [(45,56),(91,80)]:
        arr([(351,y),(362,y),(362,to),(380,to)])
    poly([(396,37),(422,68),(396,99),(370,68)],PY,A,.82)
    text(396,68,'Both\nmet?',9.1,I,True)
    arr([(422,68),(437,68),(437,49)],S,.82,(2,2))
    text(439,36,'No\nreply',8.5,S)
    text(447,58,'No',8.1,S)
    arr([(396,99),(396,107),(431,107)],T,.95)
    text(445,107,'Read',8.6,T,True)
    text(432,96,'Yes',8.2,T)
    arr([(172,60),(186,60),(186,45),(205,45)],B,.86)
    arr([(165,99),(186,99),(186,91),(205,91)],T,.86)
    panel('c','Sequential retrieval on state L20',x0,140,mw,75,W,K,4)
    arr([(444,116),(444,126),(214,126),(214,140)],T,.88)
    # Each receipt determines the next group. The E icon denotes an omitted read.
    for x,code,title,out in [(60,'C','Condenser','Heat rejection'),(173,'P','Power meter','Check time window'),(286,'M','Follow-up','Intervals differ'),(402,'','Stop retrieval','E not read')]:
        text(x,152,(code+'   ' if code else '')+title,9.6,I,True)
        text(x,204,out,9.0,R if x in (286,402) else K)
    hx(60,178);meter(173,178);window(286,178)
    for e,f in [(92,145),(200,250),(323,374)]:right(e,178,f)
    poly([(394,165),(408,165),(416,173),(416,183),(408,191),(394,191),(386,183),(386,173)],PR,R,.88)
    for x in (395.5,403):box(x,171,3.7,14,R,N,0,.4)
    panel('d','Physical evidence for the residual',x0,238,mw,88,'#F6F9FD',B,3)
    arr([(60,215),(60,220),(186,220),(186,238)],B,.75,(2,1.8))
    arr([(286,215),(286,238)],B,.75,(2,1.8))
    # A pair of insets expands the physics, not a second retrieval path.
    box(12,246,209,72,'#E9F2FC','#8DA6C4',.64,2,(2,1.5))
    box(230,246,225,72,'#F0EDFC','#A197C2',.64,2,(2,1.5))
    text(21,257,'Condenser water',9.4,B,True,'left')
    for i,(t,u) in enumerate([('Flow',f"{water['fc']:.3f} m³/h"),('Inlet',f"{water['ci']:.3f} °C"),('Outlet',f"{water['co']:.3f} °C")]):
        yy=274+15*i
        text(21,yy,t,8.5,K,False,'left')
        text(103,yy,u,8.5,K,False,'right')
    line([(110,269),(114,269),(114,310),(110,310)],B,.72)
    right(114,289,127,B)
    text(171,277,'H = κ V ΔT',10.8,I,False,it=True)
    text(171,289,'Outlet − inlet',8.4,S)
    chip(171,305,76,15,Hval,'#D1E7FF',B,B,9.5,1.3,True)
    text(239,257,'Whole-unit heat balance',9.4,V,True,'left')
    for x,var,fc,c,label in [(256,'H',PB,B,'Available'),(311,'Q',W,S,'Unread'),(364,'P',PR,R,'Misaligned'),(427,'B',Y,A,'Deferred')]:
        chip(x,282,25,20,var,fc,c,c,10.5,0,True)
        text(x,305,label,8.6,c)
    for x in (284,337):
        circ(x,282,6.2,W,K,.7)
        line([(x-3.4,282),(x+3.4,282)],K,1)
    right(377,282,412)
    panel('e','Receipt verification',x0,349,260,43,W,K,3)
    sheet(24,371);text(44,365,'Record and',8.7,K,False,'left');text(44,377,'read order',8.7,K,False,'left')
    right(92,371,110)
    text(151,365,'Evidence and',8.7);text(151,377,'deferral reason',8.7)
    right(191,371,211)
    shield(232,371)
    arr([(183,326),(183,349)],K,.8)
    panel('f','Verified response',279,349,end-279,43,'#FFF7EE',A,3)
    right(264.5,371,279)
    text(371,362,'Defer the residual calculation',9.4,A,True)
    text(371,379,'Power and water intervals differ.',9.0)
    release('Fig01')

if __name__=='__main__':
    detailed()
