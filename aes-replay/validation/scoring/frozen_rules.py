"""Frozen text-only controls for the new wording check.

The archive argument references aes-replay at f331330547d480fa03e1107e580a19ae95ffc344.
No order metadata, answers, model decisions, field names from the new test,
or measurement records enter either the selector or the event classifier.
"""
import re
import unicodedata

# Exact historical withdrawal override in matched_replay.py, SHA256
# 25adc33a373a3122741f89517e918a13e7a6466038b9a2380c217e36ef735632
cue = re.compile(r'无任务|取消|撤回|收回|no job|cancel|withdr',re.I)

def old_route(text, baseline, field, role):
    return field.authority(text,baseline) if role else baseline.G[baseline.route_rule(text)]

def old_status(text, baseline, event):
    return str((baseline.target_rule if event else baseline.status_rule)(text))

# Additional hand-built comparator. Deliberately developed without the new test text.
# Rank clauses by lifecycle / engineering authority and abstain on ambiguous ties.
split = re.compile(r'[。!?！？；;|｜\n，,]+|(?<!\d)\.(?:\s|$)|\s+/\s+|\s+(?:but|whereas|instead)\s+|但(?:是)?|改为',re.I)
active = re.compile(r'现行|当前|本次|本班|当班|此次|现在|本轮|本期|现需|现要|现用|本日|今日|实际|已确认|当日|最新|生效|有效|正式|确定|指定|选中|勾选|签发|签批|批准|授权|最终|核准|下达|值长|主项|主单|执行项|采纳|应办|唯一|以此为准|current|active|valid|approved|authori[sz]|accepted|today|this (?:cycle|shift|period|round|month|week)|actual|signed|final|latest|official|primary|selected|checked|mandatory|confirmed|in force|lead\b|supervisor|binding|effective',re.I)
legacy = re.compile(r'历史|旧|过期|原先|原单|旧单|原来|之前|昨日|昨天|前次|上次|上月|上期|前班|上班次|上一|上轮|往期|前一|早先|初稿|草稿|草案|原稿|初版|作废|无效|失效|过时|存档|归档|留档|备查|备选|候选|参考|仅供|示例|样例|建议|提议|未选|未勾|未批|不采纳|实习|可选|无须|不用|无需|不要|不必|忽略|不再|暂缓|撤销|撤回|取消|删除|不算|old\b|obsolete|former|previous|prior\b|earlier|last (?:shift|cycle|period|round|month|week)|yesterday|superseded|histor|archive|reference|record only|sample|example|proposal|suggest|recommend|draft|candidate|backup|secondary|alternative|optional|unchecked|unselected|inactive|invalid|expired|outdated|void|rescind|withdraw|cancel|discard|disregard|ignore|not (?:required|chosen|selected|requested|approved|active)|do not|omit|exclude|skip\b|instead of|training only',re.I)
demand = re.compile(r'计算|核算|求|查|填写|填报|填入|回报|输出|报送|提交|上报|请|提供|交付|核对|只需|只要|要求|改算|改报|改填|办理|执行|需要|只报|填表|request|only|need|report|return|submit|deliver|please|provide|enter\b|compute|calculate|check|verify|show|fill|record the|determine|issue\b|wants?\b',re.I)
replacement = re.compile(r'替换|代替|替代|另派|另报|改算|转算|改报|改填|更正|修订|修正|覆盖|取代|改派|新任务|新指令|new (?:assignment|request|task)|revised|revision|amend|replac|corrected|correction|supersedes|overrides',re.I)
withdraw = re.compile(r'无任务|无工单|无派工|无须回复|停止|不用回复|不答复|无需回复|不执行|不报送|作废|撤回|撤销|收回|取消|未指定|不交付|不出数|不提交|无后续|均不|无须计算|作罢|中止|终止|搁置|暂停|不再|未下达|无新|cancel|withdraw|withdrew|withdrawn|no (?:job|task|work|action|output|result|active|assignment|new|response|reply|replacement)|nothing (?:to|is)|rescind|revok|on hold|void|stand down|do not (?:reply|report|submit|send|respond)|suspend|discontinue|stop (?:all|work)|closed without',re.I)
expanded = {
    'B':r'热量差|不平衡|热差|守恒|热账|盈亏|两侧.*差|热量核对|imbalance|heat gap|energy gap|energy accounting|mismatch|heat ledger|net discrepancy',
    'K':r'每千瓦|每度|单位电|单位功|千瓦[/／]千瓦|冷电比|能效比|kw\s*/\s*kw|\bcop\b|per kw|per kwh|cooling per|performance factor',
    'H':r'冷却塔|排向|流向塔|热端|热排|水塔|排出.*热|向外.*热|塔侧|热侧|hot side|reject(?:ed|ion)?|tower side|heat dump|heat emitted|heat discharged',
    'Q':r'供冷量|冷端|冷侧|取走.*热|移除.*热|冷水侧|冷冻侧|净冷|制取.*冷|useful cooling|heat remov|heat extract|heat uptake|cooling power|cold side|chilling|refrigerating capacity',
}
def chunks(s):
    return [v.strip() for v in split.split(unicodedata.normalize("NFKC",s).casefold()) if v.strip()]

def general_route(text, baseline):
    candidates = {}
    stop = -1
    for i,part in enumerate(chunks(text)):
        if withdraw.search(part):
            stop=i
        if legacy.search(part) or withdraw.search(part):
            continue
        choice = next((q for q in 'BKHQ' if re.search(baseline.route_terms[q],part,re.I)
                       or re.search(expanded[q],part,re.I)),None)
        if choice:
            rank=4*bool(active.search(part))+3*bool(replacement.search(part))+2*bool(demand.search(part))
            candidates[choice]=max(candidates.get(choice,(-1,-1)),(rank,i))
    if not candidates:return 'U'
    high=max(v[0] for v in candidates.values())
    selected=[(k,v[1]) for k,v in candidates.items() if v[0]==high]
    if len(selected)!=1:return 'U'
    q,i=selected[0]
    if stop>=0 and (i<stop or high==0):return 'U'
    return q

deny = re.compile(r'尚未|没有|未完成|未做|未执行|未达|未验|未签|未通过|未结|未落实|未修|未解决|未能|未恢复|未开展|失败|不能|中断|搁置|撤销|拒绝|仍待|进行中|待复核|待签|待验|待执行|待确认|未确认|无记录|无结果|无回执|not\b|never|didn.t|no (?:sign|report|confirmation|completion|evidence)|unverified|unconfirmed|incomplete|awaiting|pending|unsuccessful|partial|rejected|outstanding|unresolved|in progress|still open|not done',re.I)
future = re.compile(r'预约|预定|约定|将要|稍后|稍晚|预计|拟定|安排|计划|准备|排程|排班|时限|截止|待办|明日|明天|下周|下班次|预案|预计|争取|拟于|打算|排期|预计|预估|soon|tomorrow|next (?:shift|day|week|month)|booking|booked|propos|planned|intend|plan\b|schedule|deadline|forecast|to be (?:completed|done)|later today|expected|due by',re.I)
done = re.compile(r'完成|完毕|已做|已核|已校|已验|验收|签字|已签|已确认|已通过|通过验收|已处理|已落实|已结束|已经|已执行|复核通过|成功|合格|办结|结案|完结|执行完|复位完|结单|已结|已恢复|结束|完成于|投入使用|已生效|completed?|passed|finished|done\b|successful|signed|closed|resolved|verified|carried out|executed|implemented|accepted|commissioned|performed|back in service|restored|approved|confirmed|checked|achieved',re.I)

def general_status(text, baseline):
    header,record=text.split('\n',1)
    event=re.split('：|: ',header,1)[1].casefold().strip()
    clauses=chunks(record)
    hits=[]
    for i,cl in enumerate(clauses):
        if legacy.search(cl) and not withdraw.search(cl):continue
        if deny.search(cl) or re.search(baseline.neg,cl,re.I) or withdraw.search(cl):label='1'
        elif future.search(cl) or re.search(baseline.plan,cl,re.I):label='2'
        elif done.search(cl) or re.search(baseline.pos,cl,re.I):label='0'
        else:continue
        rank=5*(event in cl)+3*bool(active.search(cl))+2*bool(replacement.search(cl))
        hits.append((rank,i,label))
    return max(hits)[2] if hits else '2'

