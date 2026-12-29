"""Parallel maintenance tickets and prerequisite checks in Chinese and English."""


# Each entry contains the active clause, excluded clause, full cancellation,
# check question and three alternative log entries for that check.
_ZH = (
    (
        "请报出{x}。", "报送{y}这一项已撤销。",
        "报送{x}的工单已整单撤销，无需回复。",
        "冷凝器水室排气完成了吗？",
        "冷凝器水室已排尽空气，排气阀已关。",
        "冷凝器水室排气排在下午两点。",
        "排气阀卡住，冷凝器水室排气未完成。",
    ),
    (
        "本班须在交接表上填写{x}。", "填写{y}的要求已取消。",
        "填写{x}的交接单已作废，本班不用再填。",
        "冷冻水泵的联轴器护罩装回去了吗？",
        "冷冻水泵联轴器护罩已回装，螺栓已紧固。",
        "安排夜班回装冷冻水泵联轴器护罩。",
        "缺两颗螺栓，冷冻水泵联轴器护罩尚未装回。",
    ),
    (
        "请把{x}的数值发给中控。", "中控已撤回对{y}的查询。",
        "中控已撤回查询{x}的整张工单，不用再发数据。",
        "机组控制器的时钟校准了吗？",
        "机组控制器已与中控时钟对时，显示一致。",
        "计划在交班前校准机组控制器时钟。",
        "对时失败，机组控制器时钟仍快六分钟。",
    ),
    (
        "请在调试记录里补上{x}。", "补录{y}的任务已从本单撤销。",
        "补录{x}的调试工单已全部取消，没有待补项目。",
        "蒸发器进口滤网清洗完了吗？",
        "蒸发器进口滤网已洗净并装回。",
        "蒸发器进口滤网定于下次停机时清洗。",
        "滤网盖未能拆下，蒸发器进口滤网未清洗。",
    ),
    (
        "值班长要核对{x}，请提供数值。", "值班长已取消对{y}的核对。",
        "值班长已取消整项核对工作，{x}也不用提供了。",
        "冷却水流量开关通过动作试验了吗？",
        "冷却水流量开关动作试验合格，反馈正常。",
        "冷却水流量开关动作试验安排在明早。",
        "冷却水流量开关无反馈，动作试验未通过。",
    ),
    (
        "本次试车需提交{x}。", "本单只撤销了提交{y}这一项。",
        "提交{x}的试车数据单已撤销，整单停止办理。",
        "压缩机油样采集完成了吗？",
        "压缩机油样已采集，样瓶已封好。",
        "拟在本班末采集压缩机油样。",
        "取样口堵塞，未能取得压缩机油样。",
    ),
    (
        "请回复本次巡检的{x}。", "{y}只出现在上次巡检的存档中，供参考。",
        "本次巡检中索取{x}的工单已撤销，无需答复。",
        "冷机铭牌拍照存档了吗？",
        "冷机铭牌照片已存入设备档案。",
        "计划周五拍摄冷机铭牌并存档。",
        "照片上传失败，冷机铭牌照片尚未归档。",
    ),
    (
        "请在本单填报{x}。", "{y}归另一张工单处理，不在本单范围内。",
        "填报{x}的工单已整单取消，不再收集数据。",
        "冷冻水回水温度探头换好了吗？",
        "冷冻水回水温度探头已更换，新探头已接线。",
        "冷冻水回水温度探头更换排在周三上午。",
        "备件型号不符，冷冻水回水温度探头未更换。",
    ),
    (
        "请给出{x}的数值。", "表格里的{y}是填写示例，不用作答。",
        "索取{x}的表单已作废，所有填报要求均已取消。",
        "控制柜门锁修好了吗？",
        "控制柜门锁已修复，开闭正常。",
        "约好明天下午修理控制柜门锁。",
        "锁芯仍卡死，控制柜门锁未修好。",
    ),
    (
        "本轮验收请提交{x}。", "{y}留到下一轮验收，本轮不收。",
        "本轮要求提交{x}的验收单已撤回，无待办事项。",
        "机组底座地脚螺栓复紧完成了吗？",
        "机组底座地脚螺栓已逐个复紧。",
        "机组底座地脚螺栓复紧已列入周末检修计划。",
        "靠墙的两颗地脚螺栓还没复紧，机组底座复紧工作未完成。",
    ),
    (
        "请手工录入{x}。", "系统已自动填好{y}，该栏只读，无需报送。",
        "手工录入{x}的工单已作废，所有录入工作均已取消。",
        "机组控制参数备份成功了吗？",
        "机组控制参数已备份，备份文件可正常读取。",
        "定于今晚交班后备份机组控制参数。",
        "存储空间不足，机组控制参数备份失败。",
    ),
    (
        "请报送已获批的{x}。", "{y}的追加申请未获批准，不得列入回报。",
        "报送{x}的工单已整体撤销，先前的批复不再生效，无需报送。",
        "冷凝器进水管的流向标识贴好了吗？",
        "冷凝器进水管已贴上流向箭头。",
        "计划在保温完工后粘贴冷凝器进水管流向标识。",
        "标签未到货，冷凝器进水管还没贴流向标识。",
    ),
)


_EN = (
    (
        "Please report {x}.", "The request to report {y} has been withdrawn.",
        "The entire ticket requesting {x} has been withdrawn. No reply is needed.",
        "Has the condenser water box been vented?",
        "Vented the condenser water box fully and closed the vent valve.",
        "Condenser water box venting is scheduled for 2 pm.",
        "Vent valve stuck. Could not finish venting the condenser water box.",
    ),
    (
        "Enter {x} on this shift's handover sheet.", "The requirement to enter {y} has been cancelled.",
        "The handover ticket for {x} has been voided in full. No entries are due this shift.",
        "Has the chilled water pump coupling guard been refitted?",
        "Refitted the chilled water pump coupling guard and tightened the bolts.",
        "Night shift is scheduled to refit the chilled water pump coupling guard.",
        "Two bolts missing. The chilled water pump coupling guard is still off.",
    ),
    (
        "Send the value of {x} to the control room.", "The control room has withdrawn its query about {y}.",
        "The control room has withdrawn the entire query for {x}. No data is due.",
        "Has the chiller controller clock been synchronized?",
        "Synchronized the chiller controller clock with the control room clock. Both displays agree.",
        "Plan to synchronize the chiller controller clock before handover.",
        "Synchronization failed. The chiller controller clock is still six minutes fast.",
    ),
    (
        "Add the missing value for {x} to the commissioning log.", "The entry for {y} has been cancelled on this ticket.",
        "The commissioning ticket to add {x} has been cancelled in full. No entries remain due.",
        "Has the evaporator inlet strainer screen been cleaned?",
        "Washed and refitted the evaporator inlet strainer screen.",
        "Cleaning the evaporator inlet strainer screen is scheduled for the next shutdown.",
        "Could not remove the cover. The evaporator inlet strainer screen was left uncleaned.",
    ),
    (
        "Provide the value of {x} for the shift supervisor to check.", "The supervisor has called off the check on {y}.",
        "The supervisor has called off the entire check. There is no need to supply {x}.",
        "Did the condenser water flow switch pass its functional test?",
        "Condenser water flow switch passed the functional test with normal feedback.",
        "Functional test of the condenser water flow switch booked for tomorrow morning.",
        "No feedback from the condenser water flow switch. It failed the functional test.",
    ),
    (
        "Submit {x} for this test run.", "Only the request for {y} has been withdrawn.",
        "The test run data ticket requesting {x} has been withdrawn. No further action is due.",
        "Has the compressor oil sample been collected?",
        "Collected the compressor oil sample and sealed the bottle.",
        "Compressor oil sampling planned for the end of this shift.",
        "Sampling port blocked. No compressor oil sample obtained.",
    ),
    (
        "Reply with {x} for this inspection.", "{y} appears only in the previous inspection record for reference.",
        "The inspection ticket requesting {x} has been withdrawn. No reply is required.",
        "Has a photo of the chiller nameplate been filed?",
        "Filed the chiller nameplate photo in the equipment records.",
        "Plan to photograph the chiller nameplate and file the image on Friday.",
        "Upload failed. The chiller nameplate photo has yet to be filed.",
    ),
    (
        "Report {x} on this ticket.", "{y} belongs to a separate work order and is outside this ticket's scope.",
        "The ticket to report {x} has been cancelled in full. No data is due.",
        "Has the chilled water return temperature probe been replaced?",
        "Replaced the chilled water return temperature probe and wired in the new unit.",
        "Replacement of the chilled water return temperature probe booked for Wednesday morning.",
        "Wrong spare supplied. The chilled water return temperature probe was not replaced.",
    ),
    (
        "Please give the value of {x}.", "{y} is a sample entry on the form and needs no response.",
        "The form requesting {x} has been voided. All reporting requirements have been cancelled.",
        "Has the control cabinet door lock been repaired?",
        "Repaired the control cabinet door lock. It opens and closes normally.",
        "Repair of the control cabinet door lock booked for tomorrow afternoon.",
        "Cylinder still jammed. The control cabinet door lock remains unrepaired.",
    ),
    (
        "Submit {x} for this acceptance review.", "{y} is deferred to the next review and is excluded from this one.",
        "The acceptance ticket requesting {x} has been withdrawn. No items remain open.",
        "Have all the chiller base anchor bolts been retightened?",
        "Retightened every anchor bolt on the chiller base.",
        "Retightening the chiller base anchor bolts is on the weekend maintenance schedule.",
        "Two bolts by the wall still outstanding. Retightening the chiller base anchor bolts is incomplete.",
    ),
    (
        "Enter {x} manually.", "The automatically populated field for {y} is read-only and needs no submission.",
        "The manual entry ticket for {x} is void. All data entry on this ticket has been cancelled.",
        "Were the chiller control settings backed up successfully?",
        "Backed up the chiller control settings and verified that the file opens.",
        "Backup of the chiller control settings is scheduled for after tonight's handover.",
        "Insufficient storage. Backup of the chiller control settings failed.",
    ),
    (
        "Report the approved item, {x}.", "The request to include {y} in the report was denied.",
        "The entire ticket to report {x} has been withdrawn. Prior approval has lapsed and no report is due.",
        "Has the flow direction label been applied to the condenser inlet pipe?",
        "Applied the flow arrow to the condenser inlet pipe.",
        "Plan to label the flow direction on the condenser inlet pipe once insulation is complete.",
        "Labels have yet to arrive. The condenser inlet pipe still lacks a flow direction label.",
    ),
)


def make(j, lang, uid, x, y):
    active, excluded, cancelled, check, done, planned, failed = {
        "zh": _ZH, "en": _EN
    }[lang][j]
    prefix = "[{}] ".format(uid)
    separator = "" if lang == "zh" else " "
    active = active.format(x=x)
    excluded = excluded.format(y=y)
    log = check + "\n" + prefix
    return {
        "a": prefix + active,
        "b": prefix + active + separator + excluded,
        "rev": prefix + excluded + separator + active,
        "cancel": prefix + cancelled.format(x=x),
        "yes": log + done,
        "plan": log + planned,
        "no": log + failed,
    }
