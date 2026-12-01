import math,json
from pathlib import Path
OUT=Path(__file__).parent;OUT.mkdir(exist_ok=True)
S=1.5875;Y=12.825;FH=114.5;SX=20.2;CX=SX+S/2;PW=10*math.sqrt(3)/2+6.8
def poly(p):return {'type':'polygon','points':p}
def rect(x0,x1,y0,y1):return poly([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
def circle(x,y,d):return {'type':'circle','center':[x,y],'radius':d/2}
# Side edge path with two projecting alignment tabs and broad nut-access shoulders.
edge=[[Y,0],[Y,20.3],[8.8,20.3],[8.8,15.9],[4.3,15.9],[4.3,28.1],[8.8,28.1],[8.8,23.7],[Y,23.7],[Y,31],[Y+4,31],[Y+4,37],[Y,37],[Y,81],[Y+4,81],[Y+4,87],[Y,87],[Y,102.5],[8.8,102.5],[8.8,98.1],[4.3,98.1],[4.3,110.3],[8.8,110.3],[8.8,105.9],[Y,105.9],[Y,FH]]
side_outer=poly(edge+[[-y,z] for y,z in reversed(edge)])
side_holes=[circle(y,10,3.4) for y in (-6,6)]+[rect(-5.2,5.2,79,93)]
for z in (36,48,60,72):
    for y in (-6,6):side_holes.append(poly([[y,z-3],[y+2.75,z-1.5],[y+2.75,z+1.5],[y,z+3],[y-2.75,z+1.5],[y-2.75,z-1.5]]))
front_outer=poly([[-26.7,0],[-4.5,0],[-4.5,8],[4.5,8],[4.5,0],[26.7,0],[26.7,FH],[-26.7,FH]])
frame_holes=[rect(-12.5,12.5,17,50),rect(-15.95,15.95,58,94)]
for x in (-CX,CX):
    for z in (22,104.2):frame_holes.append(circle(x,z,3.4))
    for z in (34,84):frame_holes.append(rect(x-(S+.2)/2,x+(S+.2)/2,z-3.1,z+3.1))
A=[[10*math.sqrt(3)/2,-5],[-10*math.sqrt(3)/2,-5],[0,10]]
B=[[-x,-y] for x,y in A]
slider=poly([[-PW,-16.8],[PW,-16.8],[PW,-9.5],[19.9,-9.5],[19.9,-5],[26,-5],[26,5],[19.9,5],[19.9,9.5],[PW,9.5],[PW,16.8],[-PW,16.8],[-PW,9.5],[-19.9,9.5],[-19.9,5],[-26,5],[-26,-5],[-19.9,-5],[-19.9,-9.5],[-PW,-9.5]])
profiles={
 'Side':{'outer':side_outer,'holes':side_holes,'local_webs':{'nut_shoulder_height':4.4,'nut_shoulder_width':4.025,'tab_projection':4,'tab_neck':6}},
 'Front':{'outer':front_outer,'holes':frame_holes},
 'Rear':{'outer':rect(-26.7,26.7,0,FH),'holes':frame_holes},
 'Mount':{'outer':rect(-PW,PW,-16.8,16.8),'holes':[circle(x,y,3.4) for x,y in A+B],'web_check_holes':[circle(x,y,3.4) for x,y in A]+[circle(x,y,5.6) for x,y in B]},
 'Slider':{'outer':slider,'holes':[circle(x,y,3.4) for x,y in A],'web_check_holes':[circle(x,y,5.6) for x,y in A],'local_webs':{'shoulder_projection':19.9-PW,'shoulder_height':4.5,'tab_projection':6.1,'tab_neck':10}},
 'Base':{'outer':rect(-32.7,32.7,-32.7,32.7),'holes':[circle(x,y,3.4) for a in (9.5,25) for x in (-a,a) for y in (-a,a)],'web_check_holes':[circle(x,y,5.6) for a in (9.5,25) for x in (-a,a) for y in (-a,a)]},
 'Corner washer':{'outer':circle(0,0,12),'holes':[circle(0,0,3.4)]}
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
