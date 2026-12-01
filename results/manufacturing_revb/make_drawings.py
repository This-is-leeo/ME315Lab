import json, math, textwrap
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,black,white
from reportlab.lib.utils import ImageReader
R=Path(__file__).parent
OUT=R/'Drawings'/'ME315_RevB_Fabrication_Drawings.pdf'
M=json.loads((R/'checks'/'laser_manifest.json').read_text())
G=json.loads((R/'checks'/'source_geometry.json').read_text())
J=json.loads((R/'checks'/'jigs.json').read_text())
W,H=1224,792
C=canvas.Canvas(str(OUT),pagesize=(W,H));C.setTitle('ME315 Rev B - Fabrication Drawings');C.setAuthor('ME315 / Leo')
pages=[]; accent=HexColor('#173c50'); gray=HexColor('#53636c')
def txt(x,y,s,size=10,font='Helvetica',color=black):
    C.setFillColor(color);C.setFont(font,size);C.drawString(x,y,str(s))
def ln(x0,y0,x1,y1,dash=False,width=.75,color=black):
    C.setStrokeColor(color);C.setLineWidth(width);C.setDash(4,3) if dash else C.setDash();C.line(x0,y0,x1,y1);C.setDash()
def circ(x,y,r,dash=False):
    C.setStrokeColor(black);C.setLineWidth(.75);C.setDash(4,3) if dash else C.setDash();C.circle(x,y,r,stroke=1,fill=0);C.setDash()
def rect(x,y,w,h,dash=False):
    ln(x,y,x+w,y,dash);ln(x+w,y,x+w,y+h,dash);ln(x+w,y+h,x,y+h,dash);ln(x,y+h,x,y,dash)
def f(mm): return f'{mm/25.4:.4f}'
def arrow(x,y,ang):
    for a in (ang+.35,ang-.35):ln(x,y,x+5*math.cos(a),y+5*math.sin(a),width=.5)
def dimh(x0,x1,base,y,label):
    ln(x0,base,x0,y+5,width=.4,color=gray);ln(x1,base,x1,y+5,width=.4,color=gray);ln(x0,y,x1,y,width=.4)
    arrow(x0,y,0);arrow(x1,y,math.pi);C.setFillColor(white);C.rect((x0+x1)/2-40,y-3,80,14,stroke=0,fill=1)
    C.setFillColor(black);C.setFont('Helvetica',10);C.drawCentredString((x0+x1)/2,y+1,label)
def dimv(y0,y1,base,x,label):
    ln(base,y0,x-5,y0,width=.4,color=gray);ln(base,y1,x-5,y1,width=.4,color=gray);ln(x,y0,x,y1,width=.4);arrow(x,y0,math.pi/2);arrow(x,y1,-math.pi/2)
    C.saveState();C.translate(x-5,(y0+y1)/2);C.rotate(90);C.setFillColor(white);C.rect(-42,-2,84,13,stroke=0,fill=1);txt(-37,0,label);C.restoreState()
def center(x,y,r=10):ln(x-r,y,x+r,y,True,.4,gray);ln(x,y-r,x,y+r,True,.4,gray)
def notes(lines,x=857,y=645,width=49,size=11,spacing=15):
    for s in lines:
        if not s:y-=10;continue
        for line in textwrap.wrap(s,width=width,break_long_words=False,break_on_hyphens=False):txt(x,y,line,size);y-=spacing
    return y
def table(rows,x=850,y=400,widths=(105,100,100),headers=None,size=10):
    if headers:
        for i,h in enumerate(headers):txt(x+sum(widths[:i]),y,h,size,'Helvetica-Bold')
        y-=18;ln(x,y+12,x+sum(widths),y+12,width=.4,color=gray)
    for row in rows:
        for i,v in enumerate(row):txt(x+sum(widths[:i]),y,str(v),size,'Helvetica')
        y-=17
    return y
def start(no,title,part,material,qty,scale='SEE VIEW',unit='INCHES; [mm] exact tool reference'):
    pages.append({'sheet':no,'title':title,'part':part});C.setFillColor(accent);C.rect(28,714,1168,50,stroke=0,fill=1)
    txt(43,743,'ME315  /  THERMAL CONTACT TEST RIG',13,'Helvetica-Bold',white);txt(43,724,title,15,'Helvetica-Bold',white)
    txt(1003,743,'REV B',12,'Helvetica-Bold',white);txt(1003,724,f'SHEET {no:02d}',12,'Helvetica-Bold',white)
    ln(28,80,1196,80);ln(28,28,1196,28);ln(28,28,28,80);ln(1196,28,1196,80)
    for x in (500,850,1010):ln(x,28,x,80)
    txt(40,62,'PART / DOCUMENT',8,color=gray);txt(40,43,part,11,'Helvetica-Bold')
    txt(512,62,'MATERIAL',8,color=gray);txt(512,43,material,10)
    txt(862,62,'QUANTITY / SCALE',8,color=gray);txt(862,43,f'{qty}  /  {scale}',10)
    txt(1020,62,'UNITS',8,color=gray);txt(1020,43,'INCHES unless noted',10)
    txt(40,96,unit+'  |  Do not scale the PDF. DXF is the 1:1 cut master.',9,color=gray)
def finish():C.showPage()

start(1,'ASSEMBLY AND FABRICATION INDEX','ME315-REV-B','See part sheets','1',scale='REFERENCE')
img=R.parent/'cad_v2_revb'/'ME315_Contact_Rig_V2_RevB.png'
if img.exists():C.drawImage(str(img),60,170,width=565,height=440,preserveAspectRatio=True,anchor='c',mask='auto')
txt(660,664,'FABRICATED PARTS',12,'Helvetica-Bold',accent)
rows=[('M01','Lower heater block','1','02'),('M02','Upper block','1','03'),('M03','Specimen pin','2 per material','04'),('L01','Left patterned side plate','1','05'),('L02','Right patterned side plate','1','06'),('L03','Front window frame','1','07'),('L04','Rear window frame','1','08'),('L05','Load-cell mounting plate','1','09'),('L06','Sliding press plate','1','10'),('L07','Bottom mounting plate','1','11'),('L08','Spacing shim','4','12')]
table(rows,660,632,(45,255,100,55),['ID','Part','Qty','Sheet'])
notes(['Purchased parts: existing load cell and 6 x 20 mm heater; no machining drawing is required for these supplied items.','Primary drawing dimensions are inches. Metric drill diameters, M3 threads, and the exact 8 mm specimen size remain metric callouts.','All dimensions are nominal. No general fit tolerance is established by decimal places. Inspect the pin/bore fit before machining all specimens.','Deburr cut and drilled edges. Keep pin contact faces flat, square to the axis, and prepared consistently for the experiment.','This package documents geometry and fabrication. Load capacity and thermal behavior have not been qualified.'],660,360,74,10,14)
finish()

# M01 - centered coordinates: bottom face Z=0, pin face Z=17.78.
start(2,'LOWER HEATED ALUMINUM BLOCK','M01 - LOWER HEATER BLOCK','Aluminum, alloy per stock','1',scale='VIEW 2.82:1')
s=8.0;w=25.4*s;bh=17.78*s
x,y=120,444
rect(x,y,w,w);circ(x+w/2,y+w/2,4.025*s);center(x+w/2,y+w/2,35)
for a in (-9.5,9.5):
    for b in (-9.5,9.5):circ(x+w/2+a*s,y+w/2+b*s,1.5*s,True)
txt(x,y+w+20,'PIN FACE / CENTERED X-Y COORDINATES',10,'Helvetica-Bold')
dimh(x,x+w,y,y-30,'1.0000');dimv(y,y+w,x,x-32,'1.0000')
x2,y2=500,470
rect(x2,y2,w,bh);circ(x2+w/2,y2+4*s,3.025*s);center(x2+w/2,y2+4*s,32)
tip=17.78-6.5-4.025/math.tan(math.radians(59))
for a in (-4.025,4.025):ln(x2+w/2+a*s,y2+17.78*s,x2+w/2+a*s,y2+11.28*s,True)
ln(x2+w/2-4.025*s,y2+11.28*s,x2+w/2,y2+tip*s,True);ln(x2+w/2+4.025*s,y2+11.28*s,x2+w/2,y2+tip*s,True)
txt(x2,y2+bh+20,'HEATER ENTRY FACE',10,'Helvetica-Bold');dimv(y2,y2+bh,x2+w,x2+w+38,'.7000')
dimv(y2,y2+4*s,x2,x2-30,f(4));dimh(x2,x2+w,y2,y2-30,'1.0000')
x3,y3=120,200;rect(x3,y3,w,bh)
for a in (-8,8):circ(x3+w/2+a*s,y3+10*s,1.25*s);circ(x3+w/2+a*s,y3+10*s,1.5*s,True);center(x3+w/2+a*s,y3+10*s,12)
txt(x3,y3+bh+20,'EITHER SIDE GUIDE FACE',10,'Helvetica-Bold');dimv(y3,y3+10*s,x3+w,x3+w+34,f(10));dimh(x3+w/2-8*s,x3+w/2+8*s,y3+10*s,y3-26,f(16))
notes(['BLANK: 1.0000 x 1.0000 x .7000.','A - Pin seat, centered X=Y=0: DIA .3169 [8.05] x .2559 [6.5] full-diameter depth from pin face. Retain a standard 118 deg drill point. Total depth to tip .3511 [8.9185].','B - Heater through-bore: DIA .2382 [6.05], parallel Y. Axis X=0 and Z=.1575 [4.0] above bottom.','C - Side guide attachments: 2 x M3x0.5-6H on EACH opposite X face, 8 mm full thread depth. Y=+/- .3150 [8]; Z=.3937 [10].','D - Base attachment: 4 x M3x0.5-6H from bottom, 6 mm full thread depth. X,Y=+/- .3740 [9.5].','Use a 2.5 mm tap drill for M3. Allow extra drill-point and tap lead below the stated full thread depth; do not break through. CAD blind bottoms are schematic.','The finished heater bore and pin seat have about .0723 [1.8365] minimum web at their nearest point.'],857,655,47,10.5,14)
table([('D1-D4','+/- .3740','+/- .3740')],500,280,(100,90,90),['Bottom holes','X','Y'])
notes(['Suggested order: square blank, machine pin seat and heater bore, drill/tap side and base attachments, deburr and clean. Use J1, J2, J4 and J5 for locating/spotting.'],500,225,42,10,14)
finish()

start(3,'UPPER ALUMINUM BLOCK','M02 - UPPER BLOCK','Aluminum, alloy per stock','1',scale='VIEW 2.82:1')
x,y=120,423;rect(x,y,w,w);center(x+w/2,y+w/2,28)
rel=[]
up=next(c for c in G['components'] if c['name']=='Upper aluminum block')
for q in up['bodies'][0]['cylinders']:
    if abs(q['diameter_mm']-5.8)<.01:rel.append(q['origin_mm'][:2])
for i,(a,b) in enumerate(rel):
    # Clip the relief circle to the stock outline (one circle breaks through the edge).
    C.saveState();pp=C.beginPath();pp.rect(x,y,w,w);C.clipPath(pp,stroke=0);circ(x+w/2+a*s,y+w/2+b*s,2.9*s);C.restoreState()
    center(x+w/2+a*s,y+w/2+b*s,12);txt(x+w/2+a*s+10,y+w/2+b*s+8,f'R{i+1}',9)
for a in (-9.5,9.5):
    for b in (-9.5,9.5):circ(x+w/2+a*s,y+w/2+b*s,1.25*s);circ(x+w/2+a*s,y+w/2+b*s,1.5*s,True)
txt(x,y+w+20,'MOUNTING-FACE COORDINATE PLAN',10,'Helvetica-Bold');dimh(x,x+w,y,y-30,'1.0000');dimv(y,y+w,x,x-32,'1.0000')
txt(130,370,'X right / Y up; origin at block center',10,color=gray)
x2,y2=500,470;rect(x2,y2,w,bh)
for a in (-4.025,4.025):ln(x2+w/2+a*s,y2+bh,x2+w/2+a*s,y2+11.28*s)
ln(x2+w/2-4.025*s,y2+11.28*s,x2+w/2,y2+tip*s);ln(x2+w/2+4.025*s,y2+11.28*s,x2+w/2,y2+tip*s)
txt(x2,y2+bh+20,'CENTER SECTION / PIN FACE AT TOP',10,'Helvetica-Bold');dimv(y2,y2+bh,x2+w,x2+w+36,'.7000')
dimv(y2+11.28*s,y2+bh,x2,x2-34,f(6.5));dimh(x2,x2+w,y2,y2-30,'1.0000')
notes(['BLANK: 1.0000 x 1.0000 x .7000.','Pin seat on opposite face: same DIA .3169 [8.05], .2559 [6.5] full-diameter depth and 118 deg point as M01.','Mount face: 4 x M3x0.5-6H, 6 mm full thread depth at X,Y=+/- .3740 [9.5]. Use 2.5 mm tap drill; allow drilling/tap lead.','R1-R3 - bolt-head reliefs: DIA .2283 [5.8] x .1260 [3.2] deep from mount face. These are clearance pockets, not threaded load-cell mounting holes.','R1 breaks through the adjacent stock edge by about .0079 [0.2]; preserve this modeled clearance.','Keep the mounting-face relief pattern aligned with the three load-cell screws in plate L05. The four threaded corner holes are symmetric.','Use J1, J2 and J3 for locating/spotting.'],857,655,47,10.5,14)
table([(f'R{i+1}',f(a),f(b)) for i,(a,b) in enumerate(rel)],500,320,(60,110,110),['Relief','X (inch)','Y (inch)'])
table([('R'+str(i+1),f'{a:.5f}',f'{b:.5f}') for i,(a,b) in enumerate(rel)],500,210,(60,110,110),['Exact ref.','X (mm)','Y (mm)'])
finish()

start(4,'COMMON SPECIMEN PIN / ALL THREE MATERIALS','M03 - SPECIMEN PIN','Steel / aluminum / brass; record alloy','2 EACH',scale='MAIN 5.64:1')
ch=4.025/math.tan(math.radians(59));total=15+6.5+ch;pc=4/math.tan(math.radians(59));straight=total-pc
ps=16;x0,y0=150,465
p=[(0,-4),(straight,-4),(total,0),(straight,4),(0,4),(0,-4)]
for a,b in zip(p,p[1:]):ln(x0+a[0]*ps,y0+a[1]*ps,x0+b[0]*ps,y0+b[1]*ps,width=1)
ln(x0-20,y0,x0+total*ps+20,y0,True,.4,gray)
for q in (3,8):circ(x0+q*ps,y0,.75*ps);center(x0+q*ps,y0,18)
ln(x0+15*ps,y0-4*ps-10,x0+15*ps,y0+4*ps+10,True,.4,gray)
txt(x0,y0+94,'CONTACT FACE',10,'Helvetica-Bold');txt(x0+15*ps-22,y0+94,'BLOCK FACE',10,'Helvetica-Bold')
dimh(x0,x0+3*ps,y0,365,f(3));dimh(x0+3*ps,x0+8*ps,y0,365,f(5));dimh(x0,x0+15*ps,y0-4*ps,325,f(15));dimh(x0,x0+total*ps,y0-4*ps,285,f(total));dimv(y0-4*ps,y0+4*ps,x0,x0-45,'DIA '+f(8))
txt(x0+straight*ps-18,y0+84,'118 deg included point',11)
cx,cy=640,200;es=10;circ(cx,cy,4*es);center(cx,cy,50)
ln(cx-.75*es,cy+4*es,cx-.75*es,cy);ln(cx+.75*es,cy+4*es,cx+.75*es,cy);ln(cx-.75*es,cy,cx+.75*es,cy)
txt(cx-65,cy-65,'TC HOLE SECTION',10,'Helvetica-Bold');dimv(cy,cy+4*es,cx+.75*es,cx+60,f(4))
notes(['TURN FROM 8 mm nominal stock. Finished diameter DIA .3150 [8.000 mm nominal]. Do not substitute a 5/16 inch pin.','Exposed length: .5906 [15.0] from block face to flat contact face.','Overall length: '+f(total)+f' [{total:.5f} mm]. Cylindrical length before point: {f(straight)} [{straight:.5f} mm].','Machine the embedded end with a 118 deg included cone to match the block drill point. Retain the 8 mm diameter over the inserted straight section.','2 x DIA .0591 [1.5] radial blind TC holes, on the same side. First center .1181 [3.0] from contact face; second .3150 [8.0] from contact face. Spacing .1969 [5.0].','Full-diameter hole depth .1575 [4.0] from the tangent OD to the pin axis. Allow only the drill point beyond this depth; do not drill through.','Prepare both flat contact faces consistently. Keep holes and contact faces free of burrs.','Make one top/bottom pair per material. J6/J7 locate the TC holes from the contact face.'],857,655,47,10.5,14)
finish()

def laser_sheet(idx,part,id):
    name=part['file'].replace('_IN.dxf','');title=name.replace('_',' ').upper()
    start(idx,title,id+' - '+title,part['material'],str(part['quantity']),scale='PROFILE VIEW')
    b=part['bbox_mm'];bw=b[2]-b[0];bhh=b[3]-b[1];sc=min(450/bhh,580/bw,11)
    xx=140+(580-bw*sc)/2;yy=180+(450-bhh*sc)/2
    for typ,v in part['primitives_mm']:
        if typ=='LINE':ln(xx+(v[0]-b[0])*sc,yy+(v[1]-b[1])*sc,xx+(v[2]-b[0])*sc,yy+(v[3]-b[1])*sc)
        else:circ(xx+(v[0]-b[0])*sc,yy+(v[1]-b[1])*sc,v[2]*sc)
    dimh(xx,xx+bw*sc,yy,yy-30,f(bw));dimv(yy,yy+bhh*sc,xx,xx-38,f(bhh))
    circles=[v for t,v in part['primitives_mm'] if t=='CIRCLE']
    n=['CUT MASTER: '+part['file'],'Material thickness '+f(part['thickness_mm'])+f" [{part['thickness_mm']:.3f} mm].",'Cut at 1:1 INCH scale. DXF coordinates are inches and INSUNITS=1. No countersink outlines, text, centerlines, or dimension geometry are present in the cut file.','Deburr. All pieces are flat; no bends.']
    if 'patterned_side' in name:n+=['Two DIA .1339 [3.4] M3 clearance holes. Width includes the projecting tabs.','Captive-nut pockets fit nominal M3 nuts: 5.7 mm across flats in Z and 2.6 mm axial thickness; verify purchased nuts.','Vertical guide slot: .4094 [10.4] wide; slide tabs are .3937 [10.0] deep. Pattern and stepped outline are controlled by the DXF.']
    if 'window_frame' in name:n+=['Four DIA .1339 [3.4] corner fastener holes.','Front/rear guide faces sit 0.125 mm from the 25.4 mm blocks. Retain the guide crossbar.','Four tab slots are .1339 [3.4] wide x .2441 [6.2] tall. Slot/tab and pocket contours are controlled by the DXF.']
    if name=='Sliding_press_plate':n+=['No secondary holes or countersinks. Keep both tabs joined to the main plate.','Tab depth (Y): .3937 [10.0]. Plate center square is 1.0000 [25.4].']
    if name=='Load_cell_mounting_plate':
        n+=['Seven DIA .1339 [3.4] through holes.','SECONDARY: countersink the FOUR corner holes on the load-cell face: DIA .2205 [5.6], 90 deg included, nominal .0433 [1.1] deep.','Leave the three 20 mm pitch-circle load-cell clearance holes unsunk. Match original load-cell hole pattern.']
        for a in (-9.5,9.5):
            for z in (-9.5,9.5):circ(xx+(a-b[0])*sc,yy+(z-b[1])*sc,2.8*sc,True)
    if name=='Bottom_mounting_plate':
        n+=['4 outer DIA .1772 [4.5] M4 clearances on a 1.9685 [50.0] square. Countersink TOP: DIA .3307 [8.4], 90 deg, .0768 [1.95] deep.','4 inner DIA .1339 [3.4] M3 clearances on a .7480 [19.0] square. Countersink UNDERSIDE: DIA .2205 [5.6], 90 deg, .0433 [1.1] deep.','Countersinks are SECONDARY MACHINING only. Hole axes are centered in the plate.']
        for a in (-25,25):
            for z in (-25,25):circ(xx+(a-b[0])*sc,yy+(z-b[1])*sc,4.2*sc,True)
        for a in (-9.5,9.5):
            for z in (-9.5,9.5):circ(xx+(a-b[0])*sc,yy+(z-b[1])*sc,2.8*sc,True)
    if name=='Guide_spacing_shim':n+=['DIA .2362 [6.0] outside, DIA .1339 [3.4] inside.','Use .0118 [0.3] aluminum shim stock; this part is NOT cut from 1/8 inch plate. Standard matching shims may be substituted.']
    yy2=notes(n,857,655,47,10.5,14)
    if circles and len(circles)<=8:
        rows=[(str(i+1),f(v[0]),f(v[1]),f(2*v[2])) for i,v in enumerate(circles)]
        table(rows,857,min(yy2-25,310),(24,70,70,95),['#','X','Y','DIA'],size=9)
        txt(857,min(yy2-25,310)-len(rows)*17-36,'Hole coordinates use the DXF origin.',9,color=gray)
    finish()
for idx,part in enumerate(M,5): laser_sheet(idx,part,'L'+f'{idx-4:02d}')

start(13,'PRINTED BLOCK GUIDES / DATUM AND HOLE LOCATIONS','J1-J5 - BLOCK SPOTTING CAPS','PETG or other rigid printable polymer','1 EACH',scale='REFERENCE',unit='Jig dimensions below in mm. STLs are in millimeters; do not scale them to inches.')
for i,j in enumerate(J[:5]):
    col=i%3;row=i//3;xx=60+col*380;yt=650-row*267
    txt(xx,yt,j['file'].replace('_',' '),11,'Helvetica-Bold',accent)
    bw,bh=j['block_face_mm'];sc=3.3;xb=xx+25;yb=yt-145
    rect(xb-4*sc,yb-4*sc,(bw+8.3)*sc,(bh+8.3)*sc)
    rect(xb,yb,(bw+.3)*sc,(bh+.3)*sc,True)
    for a,b,diam in j['holes_mm']:circ(xb+a*sc,yb+b*sc,diam/2*sc)
    txt(xb-20,yb-32,'X0/Y0 DATUM CORNER',8,'Helvetica-Bold')
    txt(xx+160,yt-33,f'Socket {bw+.3:.2f} x {bh+.3:.2f}',10)
    txt(xx+160,yt-50,'Plate 8; socket depth 12',10)
    txt(xx+160,yt-73,'Hole X / Y / DIA (mm)',9,'Helvetica-Bold')
    for k,(a,b,diam) in enumerate(j['holes_mm']):txt(xx+160,yt-91-k*15,f'{a:.4f} / {b:.4f} / {diam:.2f}',8.5)
    txt(xx,yt-210,'Block seats on inner floor; push to X0 and Y0.',9)
    txt(xx,yt-225,'The external corner notch marks the datum corner.',9)
notes(['PRINT: flat closed face on bed; open socket up. Suggested 0.20 mm layers, 4+ perimeters, solid guide floor.','The socket has 0.30 mm clearance only at the opposite X/Y walls. Fit-test one cap first; clamp block firmly against the marked datum walls.','Guide holes are clearance guides, not precision drill bushings. Use for locating/light spotting; finish holes with the jig removed or use fitted metal bushings.','Clamp work and jig. Use cold parts only, and remove every jig before heating or applying test load.','J2 is shared by lower-base and upper mounting-face M3 patterns. J5 works on both opposite lower-block sides.'],820,380,48,10,14)
finish()

start(14,'PRINTED PIN THERMOCOUPLE GUIDE / ASSEMBLY','J6 + J7 - PIN TC GUIDE','Printed polymer; M3 screws','1 SET',scale='REFERENCE',unit='Jig dimensions below in mm; exact 8 mm pins. STLs remain millimeters.')
ss=7;xx=175;yy=375
rect(xx-14*ss,yy,28*ss,32*ss)
rect(xx-6*ss,yy+3*ss,12*ss,29*ss,True)
ln(xx-14*ss,yy+3*ss,xx+14*ss,yy+3*ss,width=1.2)
for a in (-10,10):
    for b in (8,24):circ(xx+a*ss,yy+b*ss,1.25*ss)
for b in (6,11):center(xx,yy+b*ss,12)
txt(xx-95,yy+245,'J6 BASE / PLAN',11,'Helvetica-Bold');txt(xx-85,yy-28,'Pin contact face stops at Y=3',10)
xc=580;rect(xc-14*ss,yy+3*ss,28*ss,28*ss)
for a in (-10,10):
    for b in (8,24):circ(xc+a*ss,yy+b*ss,1.7*ss)
for b in (6,11):circ(xc,yy+b*ss,.85*ss)
circ(xc,yy+21*ss,1.25*ss)
txt(xc-95,yy+245,'J7 COVER / PRINT FACE',11,'Helvetica-Bold')
txt(xc-95,yy-28,'Guide holes at Y=6 and 11',10)
cx,cy=220,205;vs=8
for a,b in zip([(-14,0),(14,0),(14,10),(6,10),(0,4),(-6,10),(-14,10),(-14,0)],[ (14,0),(14,10),(6,10),(0,4),(-6,10),(-14,10),(-14,0),(-14,0)]):ln(cx+a[0]*vs,cy+a[1]*vs,cx+b[0]*vs,cy+b[1]*vs)
circ(cx,cy+(4+4*math.sqrt(2))*vs,4*vs)
rect(cx-14*vs,cy+14*vs,28*vs,6*vs)
txt(cx-98,cy-25,'ASSEMBLED V SECTION',10,'Helvetica-Bold')
notes(['Print both pieces broad flat face down. The J7 feet point upward during printing; invert J7 over the base during use.','Assembled feet sit on the base at Z=10; cover underside is Z=14. Pin axis is Z=9.6569.','4 x M3x16 screws through the cover into the base. Clean/tap the four 2.5 mm base pilot holes M3x0.5.','Tap the center 2.5 mm cover pilot M3x0.5 for a short, gently tightened clamp screw. Locate the flat contact face against the integral stop.','DIA 1.7 mm guides locate a 1.5 mm drill at 3 and 8 mm from the contact face.','Set depth from the actual pin OD: 4 mm full-diameter depth to the pin axis, plus drill point only. Do not use the cover as a depth datum.','Use for spotting; finish in a drill press or with metal bushings. Never hold the jig by hand while drilling. Check fit and hole spacing on scrap first.'],857,655,47,10.5,14)
finish()
C.save()
(R/'checks'/'drawing_index.json').write_text(json.dumps(pages,indent=2))
print('DRAWINGS_COMPLETE',len(pages),OUT)
