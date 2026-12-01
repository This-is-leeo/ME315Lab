"""Millimeter STL for the two M3 tapping pilots on either side of the ME315 lower block."""
from pathlib import Path
import math, struct, json, re
from collections import defaultdict, deque
import numpy as np

BASE=Path(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab')
OUT=BASE/'results/ME315_Bottom_Block_Drill_Guide'
OUT.mkdir(parents=True,exist_ok=True)
STEP=BASE/'results/ME315_RevF/ME315_Contact_Rig_V2_RevF.step'
# Independently recover the hole axes from the current assembly STEP export.
entities={int(k):v for k,v in re.findall(r'#(\d+)\s*=\s*(.*?);',STEP.read_text(),re.S)}
source_axes=[]
for k,v in entities.items():
    if not v.startswith('CYLINDRICAL_SURFACE'):continue
    refs=list(map(int,re.findall(r'#(\d+)',v)))
    axis=entities[refs[0]]; refs2=list(map(int,re.findall(r'#(\d+)',axis)))
    point=entities[refs2[0]]
    nums=re.search(r'\(([-+\d.Ee, ]+)\)\)',point)
    if not nums:continue
    xyz=[float(x) for x in nums.group(1).split(',')]
    radius=float(re.search(r',([-+\d.Ee]+)\)$',v.strip()).group(1))
    if len(xyz)==3 and abs(abs(xyz[0])-12.7)<1e-5 and abs(abs(xyz[1])-6)<1e-5 and abs(xyz[2]-10)<1e-5 and abs(radius-1.2645)<1e-5:
        source_axes.append(xyz)
assert len(source_axes)==4,source_axes

BLOCK_WIDTH=25.4
FIT_CLEARANCE=.4 # total side-to-side clearance; 0.2 mm per side
LIP=4.0
WIDTH=BLOCK_WIDTH+FIT_CLEARANCE+2*LIP # 33.8
HEIGHT=17.78+LIP # 21.78
GUIDE_LENGTH=8.0
FENCE_HEIGHT=14.0 # six mm of wrap beyond the back of the guide face
BORE_RADIUS=1.35 # nominal 2.7 mm bore, intended for 2.5 mm tapping drill
ENTRY_RADIUS=1.85
ENTRY_DEPTH=.5
XC=WIDTH/2
HOLES=[(XC-6,LIP+10),(XC+6,LIP+10)]
XS=[0,LIP,XC,WIDTH-LIP,WIDTH]
YS=[0,LIP,HEIGHT]
vertices=[];faces=[];index={}
def vertex(p):
    key=tuple(round(float(x),9) for x in p)
    if key not in index:index[key]=len(vertices);vertices.append(key)
    return index[key]
def tri(a,b,c):
    ids=(vertex(a),vertex(b),vertex(c))
    assert len(set(ids))==3
    faces.append(ids)
def quad(a,b,c,d):tri(a,b,c);tri(a,c,d)
def perimeter(x0,x1,y0,y1):
    corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    pts=[]
    for i,a in enumerate(corners):
        b=corners[(i+1)%4]
        n=math.ceil(math.dist(a,b)/.2)
        for j in range(n):pts.append((a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n))
    return pts
def elevation(i,j):return GUIDE_LENGTH if j==1 and i in (1,2) else FENCE_HEIGHT
for i in range(4):
    for j in range(2):
        x0,x1,y0,y1=XS[i],XS[i+1],YS[j],YS[j+1]
        top=elevation(i,j)
        boundary=perimeter(x0,x1,y0,y1)
        hole=HOLES[i-1] if j==1 and i in (1,2) else None
        if hole:
            cx,cy=hole
            def circle(p,r,z):
                dx,dy=p[0]-cx,p[1]-cy
                n=math.hypot(dx,dy)
                return cx+r*dx/n,cy+r*dy/n,z
            for k,p in enumerate(boundary):
                q=boundary[(k+1)%len(boundary)]
                ot0,ot1=(*p,top),(*q,top)
                it0,it1=circle(p,BORE_RADIUS,top),circle(q,BORE_RADIUS,top)
                ob0,ob1=(*p,0),(*q,0)
                ib0,ib1=circle(p,ENTRY_RADIUS,0),circle(q,ENTRY_RADIUS,0)
                im0,im1=circle(p,BORE_RADIUS,ENTRY_DEPTH),circle(q,BORE_RADIUS,ENTRY_DEPTH)
                quad(ot0,ot1,it1,it0) # top annulus, +Z
                quad(ob1,ob0,ib0,ib1) # bottom annulus, -Z
                quad(ib0,im0,im1,ib1) # chamfer wall toward the bore
                quad(im0,it0,it1,im1) # straight guide bore wall
        else:
            center=((x0+x1)/2,(y0+y1)/2)
            for k,p in enumerate(boundary):
                q=boundary[(k+1)%len(boundary)]
                tri((*center,top),(*p,top),(*q,top))
                tri((*center,0),(*q,0),(*p,0))
        for k,p in enumerate(boundary):
            q=boundary[(k+1)%len(boundary)]
            tol=1e-7
            if abs(p[0]-x0)<tol and abs(q[0]-x0)<tol:neighbor=(i-1,j)
            elif abs(p[0]-x1)<tol and abs(q[0]-x1)<tol:neighbor=(i+1,j)
            elif abs(p[1]-y0)<tol and abs(q[1]-y0)<tol:neighbor=(i,j-1)
            elif abs(p[1]-y1)<tol and abs(q[1]-y1)<tol:neighbor=(i,j+1)
            else:raise AssertionError('Unknown edge')
            ni,nj=neighbor
            bottom=elevation(ni,nj) if 0<=ni<4 and 0<=nj<2 else 0
            if bottom>=top:continue
            levels=sorted(set([bottom,top]+([GUIDE_LENGTH] if bottom<GUIDE_LENGTH<top else [])))
            for low,high in zip(levels,levels[1:]):
                quad((*p,low),(*q,low),(*q,high),(*p,high))

v=np.array(vertices,dtype=float)
f=np.array(faces,dtype=int)
edges=defaultdict(list)
for fi,(a,b,c) in enumerate(faces):
    for x,y in [(a,b),(b,c),(c,a)]:edges[tuple(sorted((x,y)))].append((fi,x,y))
assert all(len(e)==2 for e in edges.values()),[(e,vv) for e,vv in edges.items() if len(vv)!=2][:5]
assert all(e[0][1]==e[1][2] and e[0][2]==e[1][1] for e in edges.values())
adj=defaultdict(list)
for a,b in edges.values():adj[a[0]].append(b[0]);adj[b[0]].append(a[0])
visited={0};todo=[0]
while todo:
    for n in adj[todo.pop()]:
        if n not in visited:visited.add(n);todo.append(n)
assert len(visited)==len(faces)
normals=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
areas=np.linalg.norm(normals,axis=1)
assert areas.min()>1e-10
volume=float(np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()/6)
assert volume>0
analytic=WIDTH*HEIGHT*GUIDE_LENGTH+(WIDTH*LIP+2*LIP*(HEIGHT-LIP))*(FENCE_HEIGHT-GUIDE_LENGTH)-2*math.pi*(BORE_RADIUS**2*(GUIDE_LENGTH-ENTRY_DEPTH)+ENTRY_DEPTH/3*(ENTRY_RADIUS**2+ENTRY_RADIUS*BORE_RADIUS+BORE_RADIUS**2))
assert abs(volume-analytic)/analytic<.0001,(volume,analytic)
path=OUT/'ME315_Bottom_Block_2_Hole_Drill_Guide.stl'
with path.open('wb') as stream:
    stream.write(b'ME315 lower block drill guide; units mm; 2.7 bores for 2.5 M3 tapping drill'.ljust(80,b' '))
    stream.write(struct.pack('<I',len(faces)))
    for ids,norm,area in zip(faces,normals,areas):
        stream.write(struct.pack('<12fH',*(norm/area),*v[list(ids)].reshape(-1),0))
# Verify the delivered binary itself, including its triangle count and exact file length.
raw=path.read_bytes();n=struct.unpack_from('<I',raw,80)[0]
assert len(raw)==84+50*n and n==len(faces)
report={'stl':path.name,'units':'mm','source_hole_axes_mm':source_axes,'hole_spacing_mm':12,'hole_height_above_block_bottom_mm':10,'intended_drill_mm':2.5,'nominal_guide_bore_mm':2.7,'entry_chamfer_mm':.5,'block_width_mm':25.4,'capture_width_mm':25.8,'overall_size_mm':[WIDTH,HEIGHT,FENCE_HEIGHT],'drill_guidance_length_mm':GUIDE_LENGTH,'vertices':len(vertices),'triangles':len(faces),'watertight':True,'consistently_oriented':True,'connected_components':1,'volume_mm3':volume,'analytic_volume_mm3':analytic,'print_orientation':'Flat guide face down, guide bores vertical; U-shaped stops face upward; no supports.'}
(OUT/'Guide_Validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
