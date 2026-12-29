"""Frozen rule baselines, event binding and optional ratio veto used by both panels."""
import re
G="QHKBU"
route_terms=dict(Q=r'制冷|蒸发|冷冻水|取热|冷量|冷负荷|供冷|冷功率|chilled.water|evaporat|cooling (?:load|rate|duty|capacity|output)|refrigeration load',H=r'冷却|散热|排热|冷凝|放热|塔水|送到塔|heat.*reject|reject.*heat|condenser|tower|dissipat',K=r'能效|性能系数|效率|COP\b|一(?:度|千瓦)电|除以|比值|per (?:unit|kilowatt)|ratio|efficien|coefficient of performance|divid',B=r'平衡|收支|残差|闭合|差额|扣除|balance|residual|subtract|closure|conservation')
cancel=r'等候|撤回全部|全部取消|另行通知|等通知|暂停全部|还没选|作废$|暂不|没有新|都不|都搁|未决定|未确定|等指令|等值班|没定|暂缓|备选|停派|都别|待定|尚未派|不计算|未派|先不算|无需计算|wait for|await|nothing to|no (?:new|replacement|active|calculation|assignment)|on hold|pending|suspend all|cancel (?:both|all)|to be decided|not yet (?:specified|assigned)|defer|undecided|neither'
skip=r'搁置|忽略|不用|不要|不必|不算|别再|无需|不报|原先|昨天|撤回|已归档|已处理|上次|不再|已经|取消|作废|留给|不需要|later|do not|skip|hold off|previous|old |already|cancel|drop |ignore|disregard|yesterday|last (?:shift|time)|instead of|not the|rather than'
def route_rule(s,first=False):
    if not first and re.search(cancel,s,re.I):return 4
    hits=[]
    for t in re.split(r'[。，、；,.!?;]',s):
        if not first and re.search(skip,t,re.I):continue
        terms=[k for k in 'BKHQ'if re.search(route_terms[k],t,re.I)]
        if terms:hits.append(terms[0])
    return G.index(hits[0 if first else -1])if hits else 4
neg=r'未完|仍未|尚未|没有完成|未能|失败|未恢复|未落实|未实施|无法|没能|没有成功|没修|进行中|正在|仍在|还差|仍然|仍待|尚在|未曾|尚无进展|仍处|未通过|尚不|not (?:yet |been )?(?:complete|done|finish|carried|restored|repaired|implemented|returned)|hasn.t|failed|unsuccessful|without success|still (?:down|pending|out|not|in)|remains|in progress|ongoing|not yet|unfinished'
pos=r'已经|已[修恢装于更做执完在正投撤启拆通签排交确重接]|完毕|复运|恢复正常|完工|做完|通过验收|复核通过|签收|实际完成|记录确认|验收合格|\b(?:was|were|has been|have been|had been) (?:restored|repaired|carried out|done|finished|completed|replaced|commissioned|installed|removed|fixed)|\b(?:confirmed|completed|done|finished|signed off|resumed|reopened|restored|repaired|replaced|achieved|now running|back in service|back online|operational again)\b'
plan=r'拟|预计|预期|准备|目标|计划|要求|报价|定于|将|希望|应在|排期|力争|意向|待安排|安排|有望|预算|intend|propos|forecast|expect|target|schedul|will |would |planned|quote|budget|should |aims|due to|hopes|plan to|outcome by|set to'
def status_rule(s):
    text=s.split('\n')[-1];found=2
    for part in re.split(r'[。；;!?]|\.\s',text):
        if re.search(neg,part,re.I):found=1
        elif re.search(plan,part,re.I):continue
        elif re.search(pos,part,re.I):found=0
    return found

def target_rule(text):
    head,record=text.split('\n');event=re.split('：|: ',head,1)[1].lower()
    parts=[v for v in re.split(r'[。;；]|\.\s',record)if event in v.lower()]
    return status_rule(parts[-1]if parts else text)

POWER=r'(?:\bkw\b|kilowatts?\b|千瓦)'
OLD=re.compile(r'前班|早先|过去|原来|取消|无须|暂不|作废|不算|不用|不报|不要|别报|不看|搁置|不需要|下回|上次|昨天|先不|改天|归档|撤回|已处理|\b(?:cancel|ignore|disregard|omit|skip|drop|previous|yesterday|forget|old|later|void|instead of|do not|not the|hold off)\b',re.I)
def explicit_ratio(s):
    for t in re.split(r'[。；;?!？！\n]|\.\s+',s):
        if OLD.search(t) or re.search(r'取消|排除|无需|别算|不用|不需|不再|去掉|不重复|划掉|不要|\b(?:not|without|strike out|leave out|no need)\b',t,re.I):continue
        if re.search(POWER+r'\s*/\s*'+POWER,t,re.I):return True
        if re.search(POWER+r'\s+(?:of )?(?:useful )?(?:cooling|refrigeration)(?: output| duty)?\s+(?:for|per|/)\s+(?:(?:a|one|each|every|1|electrical|input)\s+){0,3}'+POWER,t,re.I):return True
        if re.search(r'(?:每|用|耗|输入)(?:一|1)?千瓦(?:电|输入)?(?:能|可|对应|得到|可供|的)?(?:供|制|换|带走)?(?:多少|几)?千瓦(?:的)?冷',t):return True
    return False
