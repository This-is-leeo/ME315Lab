from pathlib import Path
import json
R=Path(__file__).parent;R.mkdir(exist_ok=True)
old=R.parent/'cad_v2_revd'
d=json.loads((old/'profiles.json').read_text());Y=d['front_y']
edge=[[Y,0],[Y,4.2],[Y+4,4.2],[Y+4,10.2],[Y,10.2]]
for z in (24.6,104.2):
    edge.extend([[Y,z-1.6],[Y-1.5,z-1.6],[Y-1.5,z-2.85],[Y-4.1,z-2.85],[Y-4.1,z-1.6],[Y-5,z-1.6],[Y-5,z+1.6],[Y-4.1,z+1.6],[Y-4.1,z+2.85],[Y-1.5,z+2.85],[Y-1.5,z+1.6],[Y,z+1.6]])
edge.append([Y,d['height']])
d['profiles']['Side']['outer']={'type':'polygon','points':edge+[[-y,z] for y,z in reversed(edge)]}
d['profiles']['Side']['local_webs']={'alignment_tab_projection':4,'alignment_tab_neck':6}
d['profiles']['Side']['nut_slot_exception']={'pocket_height_mm':5.7,'pocket_depth_mm':2.6,'stem_width_mm':3.2,'local_shoulder_mm':1.25,'outer_bridge_mm':1.5,'minimum_4mm_waived':True}
d['profiles'].pop('Corner washer')
(R/'profiles.json').write_text(json.dumps(d,indent=2))
# Reuse the established distance check for all non-exempt features.
source=(old/'make_profiles.py').read_text();start=source.index('def segments');end=source.index('report=[]')
ns={};exec('import math\n'+source[start:end],ns)
checks=[]
for name,p in d['profiles'].items():
    holes=p.get('web_check_holes',p['holes']);gap=ns['gap']
    edge_gap=min(gap(h,p['outer']) for h in holes)
    between=min((gap(a,b) for i,a in enumerate(holes) for b in holes[i+1:]),default=100)
    low=min(edge_gap,between,*p.get('local_webs',{}).values())
    assert low>=4-1e-7,(name,low)
    checks.append({'profile':name,'minimum_non_exempt_web_mm':low,'nut_slot_exception':p.get('nut_slot_exception')})
(R/'web_checks.json').write_text(json.dumps(checks,indent=2))
print('REV_E_PROFILES_READY',[(x['profile'],round(x['minimum_non_exempt_web_mm'],4)) for x in checks])
