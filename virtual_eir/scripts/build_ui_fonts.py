"""Rebuild UI font assets. Requires fontTools[woff] and the supplied SC font faces."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset
import argparse, json
parser=argparse.ArgumentParser(description='Build common-first Noto CJK SC web fonts from full SC WOFF2 faces.')
parser.add_argument('--source', type=Path, required=True, help='Directory with NotoSansCJKsc-Regular.woff2 and NotoSansCJKsc-Bold.woff2')
parser.add_argument('--output', type=Path, required=True, help='Staging output directory; review before installing')
args=parser.parse_args()
out=args.output;out.mkdir(parents=True, exist_ok=True)
# Deterministic common set: Latin, punctuation, full-width forms, GB2312 level 1.
common=set(range(0x250))|set(range(0x2000,0x2070))|set(range(0x3000,0x3040))|set(range(0xff00,0xfff0))
for row in range(0xb0,0xd8):
 for col in range(0xa1,0xff):
  try: common.add(ord(bytes([row,col]).decode('gb2312')))
  except UnicodeDecodeError: pass

def ranges(points):
 spans=[]
 for p in sorted(points):
  if spans and p==spans[-1][1]+1: spans[-1][1]=p
  else: spans.append([p,p])
 return ','.join('U+'+(f'{a:X}' if a==b else f'{a:X}-{b:X}') for a,b in spans)
css=[];report={}
for weight,number in [('Regular','400 500'),('Bold','600 900')]:
 src=args.source/f'NotoSansCJKsc-{weight}.woff2'
 cmap=set(TTFont(src).getBestCmap());latin=set(range(0x250))|set(range(0x2000,0x2070)); groups={'latin':cmap&latin, 'common':(cmap&common)-latin}
 for cp in sorted(cmap-common): groups.setdefault(f'extra-{cp//8192:02x}',set()).add(cp)
 seen=set();sizes={}
 for name,points in groups.items():
  font=TTFont(src); opts=subset.Options();opts.layout_features=['ccmp','locl','kern','liga'];opts.name_IDs=['*'];opts.name_legacy=True;opts.name_languages=['*']
  sub=subset.Subsetter(options=opts);sub.populate(unicodes=points);sub.subset(font);font.flavor='woff2'
  filename=f'noto-sc-v2-{weight.lower()}-{name}.woff2';font.save(out/filename)
  actual=set(TTFont(out/filename).getBestCmap());assert actual==points and not seen&points;seen|=points
  sizes[name]=(out/filename).stat().st_size
  css.append("@font-face{font-family:'AIN Noto Sans';font-style:normal;font-weight:"+number+";font-display:swap;src:url('app/static/fonts/"+filename+"') format('woff2');unicode-range:"+ranges(points)+';}')
  print(weight,name,sizes[name],flush=True)
 assert seen==cmap
 report[weight]={'mappings':len(seen),'files':len(groups),'sizes':sizes}
(out/'fonts.css').write_text('\n'.join(css)+'\n')
(out/'report.json').write_text(json.dumps(report,indent=2))
print('COMPLETE',flush=True)
