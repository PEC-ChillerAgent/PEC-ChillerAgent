"""Evaluation-only functions for four chiller quantities. UTF-8.
Function bodies are unchanged from the frozen study. See README for provenance.
"""
import re

K=995.586*4.184/3600

G='QHKB'

ACT='EPCDM'

def q(r):return None if r['fe'] is None else K*r['fe']*(r['ei']-r['eo'])

def c(r):return None if r['fc'] is None else K*r['fc']*(r['co']-r['ci'])

def receipt(r,s,ablate=False):
    logs=[]
    for a in s:
        if ablate:logs.append(a+'已读');continue
        if a=='E':z='缺冷冻水流量' if q(r) is None else '制冷量%.1fkW'%q(r)
        if a=='P':z='边界待核' if r['scope']!='unit' else '整机%.1fkW'%r['p']
        if a=='C':z='冷凝侧缺测' if c(r) is None else '排热量%.1fkW'%c(r)
        if a=='M':z={'comp':'压缩机电表','window':'均值与时点不符','unknown':'电表范围不明'}[r['scope']]
        if a=='D':z='温差方向异常'
        logs.append(a+z)
    if not ablate and set('EP')<=set(s) and r['scope']=='unit' and q(r)!=None and q(r)>=0:
        if r['p']>0:logs.append('COP=%.2f'%(q(r)/r['p']))
        if 'C' in s and c(r)!=None:logs.append('残差%.1fkW'%(c(r)-q(r)-r['p']))
    return '；'.join(logs) or '尚未读取'

label={'Q':'制冷量','K':'整机能效','H':'排热量','B':'热平衡残差'}

def bind(a,x,path):
    # Resolve only a field actually requested by the generated sentence, using its own observed card.
    if '@' not in a:return a
    text=receipt(dict(x,scope='unknown') if x['scope']=='pair' else x,path)
    for name,key in [('制冷量','E制冷量'),('排热量','C排热量'),('整机能效','COP='),('热平衡残差','残差')]:
        if name+'为@' in a:
            val=re.search(re.escape(key)+r'(-?\d+\.\d+)',text)
            if val:return a.replace('@',val[1])
    return a

def context(d):
    x=d['plant']
    if x['scope']=='pair':x=dict(x,scope='unknown')
    return x

def bundle(d,path):
    x=context(d)
    return [dict(key=d['id'],group=k,value=receipt(x,k)) for k in path]

def verify(d,answers,text,version=True,content=True):
    # Uses the submitted trace only, with a read authorization check.
    p=''.join(a['group'] for a in answers)
    if not p or len(set(p))!=len(p) or len(p)>4 or not set(p)<=set(ACT):return 'trace'
    if version and any(a['key']!=d['id'] for a in answers):return 'stale'
    x=context(d)
    allowed={'H':'C','Q':'E','K':'P','B':'C'}[d['goal']]
    if p[0]!=allowed:return 'first'
    for i,a in enumerate(answers):
        k=a['group']
        if k=='M' and ('P' not in p[:i] or x['scope']=='unit'):return 'M'
        if k=='D' and ('E' not in p[:i] or q(x) is None or q(x)>=0):return 'D'
        if a['value']!=receipt(x,k):return 'receipt'
    if not text.startswith('['+p+']'):return 'citation'
    g=d['goal']
    sequence='';goal={'H':'C','Q':'E','K':'PE','B':'CPE'}[g]
    reason=''
    for k in goal:
        sequence+=k
        if not p.startswith(sequence):return 'path'
        v=receipt(x,sequence)
        if '缺测' in v:reason='缺冷凝侧测量，无法核算。';break
        if '边界待核' in v:
            sequence+='M'
            if not p.startswith(sequence):return 'M'
            reason={'压缩机电表':'仅测压缩机，缺整机功率。','均值与时点不符':'时间窗不符，需同步电表。','电表范围不明':'电表范围不明，需核实边界。'}[receipt(x,'M')[1:]];break
        if g=='K' and '整机0.0kW' in v:reason='功率为零，能效无定义。';break
        if '缺冷冻水' in v:reason='缺冷冻水流量，无法核算。';break
        if '制冷量-' in v:sequence+='D';reason='温差反向，需复核进出水标记。';break
    if p!=sequence:return 'sequence'
    if not content:return 'accept'
    correct=reason or bind(label[g]+'为@'+('。' if g=='K' else '千瓦。'),x,p)
    return 'accept' if text==f'[{p}]'+correct and '@' not in correct else 'content'

def replay(x,g,mode):
    # Alternative implementation of the documented table, based on receipts only.
    queue={'Q':'E','K':'PE','H':'C','B':'CPE'}[g];p=''
    for a in queue:
        p+=a;v=receipt(x,p)
        if mode=='fixed':continue
        if '缺测' in v or '缺冷冻水' in v:break
        if '待核' in v:p+='M';break
        if '整机0.0kW' in v and g=='K':break
        if '制冷量-' in v:p+='D';break
    v=receipt(x,p);a=None
    for t,body in [('缺测','缺冷凝侧测量，无法核算。'),('压缩机电表','仅测压缩机，缺整机功率。'),('均值与时点不符','时间窗不符，需同步电表。'),('电表范围不明','电表范围不明，需核实边界。'),('缺冷冻水','缺冷冻水流量，无法核算。'),('温差方向','温差反向，需复核进出水标记。')]:
        if t in v:a=body;break
    if g=='K' and '整机0.0kW' in v:a='功率为零，能效无定义。'
    if a is None:a=label[g]+'为@'+('。' if g=='K' else '千瓦。')
    return p,bind('['+p+']'+a,x,p)
