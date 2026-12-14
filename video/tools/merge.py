import sys,glob
from fontTools.ttLib import TTFont
from fontTools.merge import Merger
base='/tmp/claude-0/s/268168036118/scratchpad/npmf'
out='/tmp/claude-0/s/268168036118/scratchpad/fonts'
for fam,pkg in [('cormorant-garamond','fontsource-cormorant-garamond'),('montserrat','fontsource-montserrat')]:
  for w in ['500','600','700']:
    for st in ['normal','italic']:
      parts=[]
      for sub in ['latin','latin-ext','cyrillic','cyrillic-ext']:
        fs=glob.glob(f'{base}/*{fam}*/package/files/{fam}-{sub}-{w}-{st}.woff')
        if fs:
          f=TTFont(fs[0]); f.flavor=None; p=f'/tmp/claude-0/s/268168036118/scratchpad/tools/_{sub}.ttf'; f.save(p); parts.append(p)
      m=Merger().merge(parts)
      m.save(f'{out}/{fam}-{w}-{st}.ttf')
      cm=m.getBestCmap(); need='әғқңөұүһіӘҒҚҢӨҰҮҺІ'
      print(fam,w,st,'missing:',[c for c in need if ord(c) not in cm])
