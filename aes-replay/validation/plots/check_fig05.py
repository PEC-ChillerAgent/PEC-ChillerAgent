"""Check the eight by 32 matrix from recorded actions and tool judgements.
Run with CPython 3.13 and assertions enabled. Set PEC_REPLAY_DATA to the
aes-replay root. Add a PDF filename to check plotted cells using PyMuPDF.
The optional --csv FILE saves the computed matrix as a plain table.
"""
import argparse
import collections
import csv
import itertools
import json
import os
import random
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

if not __debug__:
    raise RuntimeError('Run with assertions enabled.')
root=Path(os.environ.get('PEC_REPLAY_DATA', '.')).resolve()
sys.path.insert(0,str(root))
from baselines import explicit_ratio
policies=['mixed','no_status','fixed','main','unit','uncertain','random','always']
seeds=['CE_'+s for s in ('20261225','17','41','73','109')]
families=[f'N{k:02d}' for k in range(1,33)]
roles=[('a','yes'),('b','yes'),('a','plan'),('a','no'),('cancel','yes')]

def rows(path):
    with (root/path).open(encoding='utf-8-sig')as f:
        return list(csv.DictReader(f))

def recompute():
    orders=[v for v in json.loads((root/'inputs/reference_orders.json').read_text(encoding='utf-8-sig')) if v['lang']=='zh']
    prompts=json.loads((root/'inputs/reference_prompts.json').read_text(encoding='utf-8-sig'))
    decisions={(r['method'],r['family']):r for r in rows('reference/decisions.csv') if r['lang']=='zh'}
    receipts={(r['record'],r['goal'],r['mode']):r['verdict']=='accept' for r in rows('plot_data/tool_bank.csv')}
    assert len(receipts)==240 and len(orders)==len(families) and {r['family'] for r in orders}==set(families)
    score={}
    shuffled=list(range(160))
    random.Random(25002).shuffle(shuffled)
    for seed in seeds:
        stream=[(order,field,flag) for order in orders for field,flag in roles]
        count=sum(decisions[seed,order['family']][flag]=='2' for order,_,flag in stream)
        review=set(shuffled[:count])
        for pol in policies:
            for index,(order,field,flag) in enumerate(stream):
                if index%5>1:
                    continue
                fam=order['family']
                student=decisions[seed,fam]
                key='mixed' if pol=='mixed' and field=='a' else field
                selected=student[key]
                gate=student['yes']
                if (pol=='always' or (pol=='random' and index in review) or (pol=='uncertain' and gate=='2')):
                    gate=decisions['teacher',fam]['yes']
                allowed=(gate=='0' or pol=='no_status') and selected!='U'
                if pol=='unit' and explicit_ratio(prompts[order[key]]['text']) and selected!='K':
                    allowed=False
                mode='fixed' if pol=='fixed' else 'feedback'
                ok=allowed and selected==student['target'] and receipts[student['state'],selected,mode]
                score[seed,pol,fam,field]=int(ok)
    assert len(score)==2*5*8*32
    expected={(r['method'],r['policy'],r['family']):(int(r['a']),int(r['b']),int(r['both']))
              for r in rows('reference/families.csv') if r['method']in seeds and r['lang']=='zh'}
    assert len(expected)==5*8*32
    for key in itertools.product(seeds,policies,families):
        x,y=score[key+('a',)],score[key+('b',)]
        assert (x,y,x*y)==expected[key],key
    result=[[sum(score[z,p,f,'a']*score[z,p,f,'b'] for z in seeds) for f in families]for p in policies]
    print('All 2,560 eligible replay decisions and 1,280 seed-specific family records agree.')
    print('Seed-pass counts across 256 cells:',sorted(collections.Counter(itertools.chain.from_iterable(result)).items()))
    return result

def check_pdf(path,expected):
    import pymupdf as fitz
    with fitz.open(path)as doc:
        assert len(doc)==1
        pg=doc[0]
        w,h=pg.rect.width,pg.rect.height
        assert abs(w-165*72/25.4)<.001 and abs(h-171*72/25.4)<.001
        assert not pg.get_images()
        assert all(doc.extract_font(f[0])[-1] for f in pg.get_fonts())
        spans=[s for b in pg.get_text('dict')['blocks']for l in b['lines']for s in l['spans']]
        assert min(s['size'] for s in spans)>=7.999
        glyphs=[(fitz.Rect(s['bbox']),s) for s in spans if s['text'].strip()]
        rects=[p for p in pg.get_drawings() if p.get('fill') and 10< p['rect'].width <13 and 12.9<p['rect'].height<13.2]
        assert len(rects)==256,len(rects)
        rects.sort(key=lambda p:(round(p['rect'].y0,1),p['rect'].x0))
        def lw(rgb):
            lin=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
            return sum(v*k for v,k in zip(lin,[.2126,.7152,.0722]))
        ratios=[]
        for k,item in enumerate(rects):
            rec=item['rect']
            hits=[s for bbox,s in glyphs if (bbox.tl+bbox.br)*.5 in rec]
            i,j=divmod(k,32)
            assert len(hits)==1 and hits[0]['text'].strip()==str(expected[i][j]),(i,j,hits)
            fg=lw([v/255 for v in fitz.sRGB_to_rgb(hits[0]['color'])])
            bg=lw(item['fill'])
            ratios.append((max(fg,bg)+.05)/(min(fg,bg)+.05))
            if not j:
                pct=str((Decimal(sum(expected[i]))*100/160).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
                tags=[s for bbox,s in glyphs if bbox.x0>w-40 and rec.y0<(bbox.y0+bbox.y1)*.5<rec.y1]
                assert len(tags)==1 and tags[0]['text'].strip()==pct,(i,pct,tags)
        print('All 256 plotted digits and 8 row percentages agree with the replay.')
        print('Minimum contrast for heatmap numbers: %.2f to 1.'%min(ratios))
        assert min(ratios)>4.5
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('pdf',nargs='?')
    parser.add_argument('--csv')
    args=parser.parse_args()
    expected=recompute()
    if args.csv:
        with open(args.csv,'w',encoding='utf8',newline='')as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(['policy',*families])
            for policy,row in zip(policies,expected):
                writer.writerow([policy,*row])
    if args.pdf:
        check_pdf(args.pdf,expected)
