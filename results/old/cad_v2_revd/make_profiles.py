import math,json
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
def segments(p):return list(zip(p,p[1:]+p[:1]))
def distance_point_segment(p,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)
    t=max(0,min(1,t));return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def gap(a,b):
    if a['type']=='circle' and b['type']=='circle':return math.dist(a['center'],b['center'])-a['radius']-b['radius']
    if a['type']=='circle':return min(distance_point_segment(a['center'],c,d) for c,d in segments(b['points']))-a['radius']
    if b['type']=='circle':return gap(b,a)
    return min(min(distance_point_segment(c,e,f),distance_point_segment(d,e,f),distance_point_segment(e,c,d),distance_point_segment(f,c,d)) for c,d in segments(a['points']) for e,f in segments(b['points']))
report=[]
for name,p in profiles.items():
    holes=p.get('web_check_holes',p['holes'])
    if p['outer']['type']=='circle':edge=min(p['outer']['radius']-math.dist(p['outer']['center'],h['center'])-h['radius'] for h in holes)
    else:edge=min(gap(h,p['outer']) for h in holes)
    between=min((gap(a,b) for i,a in enumerate(holes) for b in holes[i+1:]),default=100)
    minimum=min(edge,between,*p.get('local_webs',{}).values())
    assert minimum>=4-1e-8,(name,edge,between,p.get('local_webs'))
    report.append({'profile':name,'minimum_mm':minimum,'edge_mm':edge,'between_cuts_mm':between,'local_webs':p.get('local_webs',{})})
data={'sheet_mm':S,'front_y':Y,'side_x':SX,'height':FH,'mount_half_width':PW,'cell_world_holes':A,'block_world_holes':B,'profiles':profiles}
(OUT/'profiles.json').write_text(json.dumps(data,indent=2))
(OUT/'web_checks.json').write_text(json.dumps(report,indent=2))
print('PROFILE_WEBS_PASS',[(x['profile'],round(x['minimum_mm'],5)) for x in report])
