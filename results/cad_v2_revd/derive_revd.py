from pathlib import Path
import json,math
HERE=Path(__file__).parent;OLD=HERE.parent/'cad_v2_revc';HERE.mkdir(exist_ok=True)
profile_head='''import math,json
from pathlib import Path
OUT=Path(__file__).parent
old=json.loads((OUT.parent/'cad_v2_revc'/'profiles.json').read_text())
S=1.5875;Y=15.5;FH=114.5;SX=12.7;CX=SX+S/2;PW=10*math.sqrt(3)/2+6.8
def poly(p):return {'type':'polygon','points':p}
def rect(x0,x1,y0,y1):return poly([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
def circle(x,y,d):return {'type':'circle','center':[x,y],'radius':d/2}
a=Y-4.025;b=a-4.5
edge=[[Y,0],[Y,4.2],[Y+4,4.2],[Y+4,10.2],[Y,10.2],[Y,22.9],[a,22.9],[a,18.85],[b,18.85],[b,30.35],[a,30.35],[a,26.3],[Y,26.3],[Y,102.5],[a,102.5],[a,98.45],[b,98.45],[b,109.95],[a,109.95],[a,105.9],[Y,105.9],[Y,FH]]
side_outer=poly(edge+[[-y,z] for y,z in reversed(edge)])
side_holes=[circle(y,10,3.4) for y in (-6,6)]+[rect(-10.7,10.7,59.3,73.4),rect(-10.7,10.7,79,93)]
for y,z in [(y,z) for z in (36.4,44.4,52.4) for y in (-6.5,6.5)]+[(0,100),(0,108)]:
    side_holes.append(poly([[y,z-2],[y+2.75,z-1],[y+2.75,z+1],[y,z+2],[y-2.75,z+1],[y-2.75,z-1]]))
front_outer=poly([[-20,0],[-4.5,0],[-4.5,8],[4.5,8],[4.5,0],[20,0],[20,FH],[-20,FH]])
frame_holes=[poly([[-7.5,17],[7.5,17],[7.5,31],[12.5,31],[12.5,47.1],[-12.5,47.1],[-12.5,31],[-7.5,31]]),rect(-12.5,12.5,59.1,94)]
for x in (-CX,CX):
    for z in (24.6,104.2):frame_holes.append(circle(x,z,3.4))
    frame_holes.append(rect(x-(S+.2)/2,x+(S+.2)/2,4.1,10.3))
A=old['cell_world_holes'];B=old['block_world_holes']
rr=PW/(math.sqrt(3)/2)
hexplate=poly([[0,rr],[PW,rr/2],[PW,-rr/2],[0,-rr],[-PW,-rr/2],[-PW,rr/2]])
profiles={
 'Side':{'outer':side_outer,'holes':side_holes,'local_webs':{'nut_shoulder_height':4.05,'nut_shoulder_width':4.025,'tab_projection':4,'tab_neck':6}},
 'Front':{'outer':front_outer,'holes':frame_holes},
 'Rear':{'outer':rect(-20,20,0,FH),'holes':frame_holes},
 'Mount':dict(old['profiles']['Mount'],outer=hexplate),
 'Slider':{'outer':hexplate,'holes':old['profiles']['Slider']['holes'],'web_check_holes':old['profiles']['Slider']['web_check_holes']},
 'Base':old['profiles']['Base'],
 'Corner washer':{'outer':circle(0,0,11.4),'holes':[circle(0,0,3.4)]}
}
'''
old_profile=(OLD/'make_profiles.py').read_text()
(HERE/'make_profiles.py').write_text(profile_head+old_profile[old_profile.index('def segments'):])

body=(OLD/'build_revc_body.py').read_text()
body=body.replace('cad_v2_revc','cad_v2_revd').replace('Rev C','Rev D').replace('REV_C','REV_D')
body=body.replace("d.name=='ME315 Contact Rig V2 Rev B'","d.name=='ME315 Contact Rig V2 Rev C'")
body=body.replace("'Existing load cell - original geometry'","'Existing load cell - upper taps represented'")
body=body.replace("c.name.startswith('Heater cartridge')","c.name=='Original heater cartridge and leads'")
body=body.replace('RevB_before_RevC.f3d','RevC_before_RevD.f3d')
start=body.index('    for side in (-1,1):\n        for y in (-6,6):\n            oc,c=newpart(')
end=body.index("    oc,slider=sheet",start)
direct='''    for side in (-1,1):
        for y in (-6,6):
            oc,c=newpart(('L' if side<0 else 'R')+' direct block M3x8 screw '+str(y))
            xx=side*(12.7+S)
            sk=sketch(c,'x',xx,'M3 shank through sheet only');circle(sk,(xx,y,10),3)
            extrude(c,sk,-side*S,'M3 clearance shank')
            sk=sketch(c,'x',side*12.7,'Simplified M3 thread reference');circle(sk,(side*12.7,y,10),2.4)
            extrude(c,sk,-side*(8-S),'M3 thread minor-envelope reference')
            sk=sketch(c,'x',xx,'M3 screw head');circle(sk,(xx,y,10),5.5)
            extrude(c,sk,side*3,'M3 head');join_all(c);color(c,110,115,120)
            c.attributes.add('ME315','DirectMount','M3x8 passes through 1-16 sheet directly into bottom block. No sleeve, washer, shim or standoff between panel and block. Thread envelope simplified for CAD.')
'''
body=body[:start]+direct+body[end:]
body=body.replace('12 mm OD M3 washers','11.4 mm OD M3 washers')
body=body.replace('for z in (22,104.2):','for z in (24.6,104.2):')
body=body.replace('end*8.8','end*(Y-4.025)').replace('8.8-S','Y-4.025-S')
body=body.replace('circle(sk,(x,end*(Y-4.025),z),12)','circle(sk,(x,end*(Y-4.025),z),11.4)')
body=body.replace("'sheet_mm':S,'minimum_web_mm':4", "'sheet_mm':S,'minimum_web_mm':4,'no_standoffs':True,'side_mount_inner_x_mm':12.7")
(HERE/'build_revd_body.py').write_text(body)
prefix=(HERE.parent/'cad_v2_revb'/'build_revb.py').read_text().split("OUT=r'C:")[0]
prefix=prefix.replace('ip.setDistanceExtent(False,val)','ip.setDistanceExtent(False,val)\n    if cut: ip.participantBodies=list(c.bRepBodies)')
(HERE/'build_revd.py').write_text(prefix+body)
finish=(OLD/'finish_revc.py').read_text().replace('cad_v2_revc','cad_v2_revd').replace('Rev C','Rev D').replace('RevC','RevD').replace('REV_C','REV_D')
insert='''assert not any(any(v in o.component.name.lower() for v in ('sleeve','standoff','spacing','shim')) for o in r.occurrences)
direct_mounts=[]
for o in r.occurrences:
    c=o.component
    if 'hexagonal side plate' not in c.name:continue
    bb=c.bRepBodies.item(0).boundingBox
    inner=bb.minPoint.x*10 if c.name.startswith('Right') else bb.maxPoint.x*10
    assert abs(abs(inner)-12.7)<1e-6,(c.name,inner)
    direct_mounts.append({'panel':c.name,'inner_x_mm':inner,'gap_to_bottom_block_mm':0,'spacer_present':False})
report['direct_side_mounts']=direct_mounts
assert len(direct_mounts)==2
'''
finish=finish.replace("cell=next(c for c in d.allComponents",insert+"cell=next(c for c in d.allComponents")
(HERE/'finish_revd.py').write_text(finish)
print('REV_D_SCRIPTS_READY')
