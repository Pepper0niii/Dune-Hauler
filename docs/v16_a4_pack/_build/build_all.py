import sys; sys.path.insert(0,'.')
from build_pages4 import *
PAGES=[pg_cover,pg_overview,pg_exploded,pg_side,pg_plan,pg_front,pg_claw,pg_motion,pg_moods,pg_build,pg_template]
only=[int(x) for x in sys.argv[1:]]
html_s='<!doctype html><html><head><meta charset="utf-8"><title>Project Clamp v16 · Design B · A4 schematic pack</title><style>'+CSS+'</style></head><body>'
for i,p in enumerate(PAGES,1):
    if only and i not in only: continue
    html_s+=p()
html_s+='</body></html>'
open('pack.html','w').write(html_s); print('pack.html',len(html_s))
