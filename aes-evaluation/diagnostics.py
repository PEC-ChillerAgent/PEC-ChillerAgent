"""Descriptive paired diagnostics from decisions.csv. One row per block or language."""
from pathlib import Path
import csv,sys,collections
with (Path(sys.argv[1])/'decisions.csv').open(encoding='utf8') as f:rows=list(csv.DictReader(f))
out=[]
for lang in ('zh','en'):
 for i in range(13):
  item=dict(lang=lang,block=f'F{i}' if i else 'ALL')
  for kind in ['hardCE','hardKD','hardOK']:
   subset=[x for x in rows if x['method']==kind and x['lang']==lang and (not i or x['block']==f'F{i}')]
   assert len(subset)==(20 if i else 240)
   item[kind]=sum(int(x['strict'])for x in subset)
   for k in ('cancel','plan','no'):
    item[kind+'_'+k]=sum(x['yes' if k=='cancel' else k]=='0' and x['cancel' if k=='cancel' else 'a']!='U' for x in subset)
   assert sum(item[kind+'_'+k] for k in ('cancel','plan','no'))==sum(int(x['unauth'])for x in subset)
  item['KD_minus_CE']=item['hardKD']-item['hardCE'];out.append(item)
with (Path(sys.argv[1])/'blocks.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
