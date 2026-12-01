import os,math,json
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,black,white
from pypdf import PdfReader,PdfWriter
O=os.path.dirname(__file__);W,H=1224,792;S=216/25.4
with open(os.path.join(O,'RevE_checks.json')) as f:checks=json.load(f)
assert all(b['unchanged_from_RevD'] for b in checks['blocks'])
lower=next(b for b in checks['blocks'] if b['name'].startswith('Lower'))
upper=next(b for b in checks['blocks'] if b['name'].startswith('Upper'))
for b in (lower,upper):
 assert all(abs(a-v)<1e-6 for a,v in zip(b['dimensions_mm'],[25.4,25.4,17.78]))
assert sum(abs(q['diameter_mm']-2.529)<1e-5 for q in lower['cylinders'])==8
assert sum(abs(q['diameter_mm']-2.529)<1e-5 for q in upper['cylinders'])==3
assert sum(abs(q['diameter_mm']-5.8)<1e-5 for q in upper['cylinders'])==3
pdf=os.path.join(O,'ME315_RevE_Machined_Block_Drawings.pdf');c=canvas.Canvas(pdf,pagesize=(W,H))
c.setTitle('ME315 Rev E - Machined Aluminum Blocks');c.setAuthor('ME315 / Leo')
def txt(x,y,t,size=10,bold=False):
 c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,t)
def line(x1,y1,x2,y2,width=.7,dash=None):
 c.setLineWidth(width);c.setDash(dash or []);c.line(x1,y1,x2,y2);c.setDash([])
def arrow(x,y,dx,dy):
 a=4;b=1.5;p=c.beginPath();p.moveTo(x,y);p.lineTo(x+dx*a-dy*b,y+dy*a+dx*b);p.lineTo(x+dx*a+dy*b,y+dy*a-dx*b);p.close();c.drawPath(p,fill=1,stroke=0)
def hd(x1,x2,y,base,t):
 for x in (x1,x2):line(x,base,x,y+4,.35)
 line(x1,y,x2,y,.4);arrow(x1,y,1,0);arrow(x2,y,-1,0)
 c.setFont('Helvetica',9);tw=c.stringWidth(t,'Helvetica',9);c.setFillColor(white);c.rect((x1+x2-tw)/2-3,y-3,tw+6,11,fill=1,stroke=0);c.setFillColor(black);c.drawCentredString((x1+x2)/2,y,t)
def vd(y1,y2,x,base,t):
 for y in (y1,y2):line(base,y,x-4,y,.35)
 line(x,y1,x,y2,.4);arrow(x,y1,0,1);arrow(x,y2,0,-1)
 c.saveState();c.translate(x-3,(y1+y2)/2);c.rotate(90);c.setFont('Helvetica',9);tw=c.stringWidth(t,'Helvetica',9);c.setFillColor(white);c.rect(-tw/2-3,-3,tw+6,11,fill=1,stroke=0);c.setFillColor(black);c.drawCentredString(0,0,t);c.restoreState()
def rect(x,y,w,h):c.setLineWidth(1);c.rect(x,y,w*S,h*S)
def center(x,y,r):
 line(x-r-6,y,x+r+6,y,.35,[9,3,2,3]);line(x,y-r-6,x,y+r+6,.35,[9,3,2,3])
def hole(x,y,d,thread=False):
 c.setLineWidth(.8);c.circle(x,y,d*S/2);center(x,y,d*S/2)
 if thread:c.setLineWidth(.35);c.circle(x,y,1.5*S)
def leader(x,y,tx,ty,lines):
 line(x,y,tx-8,ty-15,.5);arrow(x,y,(tx-x)/max(abs(tx-x),abs(ty-y)),(ty-y)/max(abs(tx-x),abs(ty-y)))
 for i,t in enumerate(lines):txt(tx,ty-i*12,t,9)
def title(name,num):
 c.setFillColor(HexColor('#edf1f4'));c.rect(28,714,1168,50,fill=1,stroke=0);c.setFillColor(black)
 txt(43,744,'ME315  /  THERMAL CONTACT TEST RIG',11,True);txt(43,723,name,17,True)
 c.setLineWidth(1);c.rect(28,28,1168,736)
 line(28,80,1196,80)
 txt(43,61,'MATERIAL: ALUMINUM (ALLOY NOT SPECIFIED)',10,True);txt(43,43,'QTY: 1    |    REMOVE BURRS; KEEP MATING FACES FLAT',9)
 txt(510,61,'UNITS: INCH [mm]    |    SCALE: 3:1 AT 17 x 11 in',10)
 txt(510,43,'NOMINAL DIMENSIONS. DO NOT SCALE THE DRAWING.',9)
 txt(955,61,'REV E  |  2026-11-24',10,True);txt(955,43,f'ME315-MB-{num:02d}     SHEET {num} OF 2',9)
def notes(lines):
 txt(835,676,'MACHINING NOTES',12,True)
 for i,t in enumerate(lines):txt(835,653-i*15,t,10)
def table(x,y,head,rows,widths):
 height=22;total=sum(widths)
 for ri,row in enumerate([head]+rows):
  yy=y-ri*height
  if ri==0:c.setFillColor(HexColor('#edf1f4'));c.rect(x,yy-height,total,height,fill=1,stroke=0);c.setFillColor(black)
  xx=x
  for value,w in zip(row,widths):c.rect(xx,yy-height,w,height,fill=0,stroke=1);txt(xx+5,yy-14,str(value),8.5,ri==0);xx+=w
def section(x,y):
 # Section: mounting/bottom datum at top, specimen opening below.
 w=25.4;h=17.78;r=7.9375/2;dp=6.5
 pts=[(0,h),(w,h),(w,0),(12.7+r,0),(12.7+r,dp),(12.7-r,dp),(12.7-r,0),(0,0)]
 p=c.beginPath();p.moveTo(x+pts[0][0]*S,y+pts[0][1]*S)
 for a,b in pts[1:]:p.lineTo(x+a*S,y+b*S)
 p.close();c.saveState();c.clipPath(p,stroke=0)
 for v in range(-150,400,10):line(x+v,y-10,x+v+200,y+190,.25)
 c.restoreState();c.setLineWidth(1);c.drawPath(p)
 line(x+12.7*S,y-12,x+12.7*S,y+h*S+12,.35,[9,3,2,3]);vd(y,y+h*S,x+w*S+24,x+w*S,'.7000 [17.78]')
 vd(y,y+dp*S,x-22,x+(12.7-r)*S,'.2559 [6.5]')
 hd(x+(12.7-r)*S,x+(12.7+r)*S,y-23,y,'DIA .3125 [7.9375]')
 txt(x,y+h*S+20,'CENTER SECTION A-A',11,True)
 txt(x,y+h*S+7,'Mounting face at top; section excludes off-axis holes.',8)

# LOWER BLOCK
title('LOWER HEATED ALUMINUM BLOCK',1)
x,y=95,432;rect(x,y,25.4,25.4);hole(x+12.7*S,y+12.7*S,7.9375)
txt(x,y+235,'TOP / SPECIMEN FACE',11,True);hd(x,x+216,y-24,y,'1.0000 [25.4]');vd(y,y+216,x-25,x,'1.0000 [25.4]')
leader(x+12.7*S+7.9375*S/2,y+12.7*S,x+230,y+133,['5/16 FLAT-BOTTOM SEAT','DIA .3125 [7.9375]','DEPTH .2559 [6.5]','CENTERED IN X AND Y'])
# Front heater bore
x,y=480,432;rect(x,y,25.4,17.78);hole(x+12.7*S,y+4*S,6.05)
txt(x,y+172,'FRONT / HEATER ENTRY',11,True);vd(y,y+17.78*S,x+240,x+216,'.7000 [17.78]')
vd(y,y+4*S,x-22,x+12.7*S,'.1575 [4]');hd(x,x+12.7*S,y-24,y,'.5000 [12.7]')
leader(x+12.7*S+3.025*S,y+4*S,x+20,y+118,['DIA .2382 [6.05] THRU','HEATER BORE, PARALLEL Y'])
# Bottom
x,y=95,145;rect(x,y,25.4,25.4)
for a in (-9.5,9.5):
 for b in (-9.5,9.5):hole(x+(a+12.7)*S,y+(b+12.7)*S,2.5,True)
center(x+108,y+108,108);txt(x,y+235,'BOTTOM / BASE MOUNTING',11,True)
hd(x+3.2*S,x+22.2*S,y-21,y,'.7480 [19]')
# Side
x,y=480,145;rect(x,y,25.4,17.78)
for a in (-6,6):hole(x+(a+12.7)*S,y+10*S,2.5,True)
txt(x,y+173,'RIGHT SIDE / DIRECT PANEL MOUNT',11,True)
hd(x+6.7*S,x+18.7*S,y-22,y,'.4724 [12]');vd(y,y+10*S,x+240,x+216,'.3937 [10]')
txt(x,y-43,'2X M3 x 0.5 - 6H PER SIDE (4 TOTAL)',9,True)
txt(x,y-56,'FULL THREAD DEPTH .3150 [8]; MATCH OPPOSITE X FACE.',9)
notes(['1. Blank: 1.000 x 1.000 x .700 in.',
'2. Pin seat is FLAT BOTTOM; no drill cone.',
'   Use an end mill / suitable flat-bottom tool.',
'3. Seat size is nominal 5/16 inch.',
'   Final specimen fit is set during lathe fitting.',
'4. All tapped holes: M3 x 0.5 - 6H.',
'   Tap drill DIA .0984 [2.5 mm].',
'   Depths shown are FULL thread depths.',
'   Allow drill point and tap lead beyond',
'   full threads; do not break through.',
'5. Origin: center of block in X and Y;',
'   Z = 0 at bottom mounting face.',
'   Side-hole centers: Y = +/- .2362 [6],',
'   Z = .3937 [10]. Same on both X faces.',
'6. Heater bore centered on pin axis in X.',
'   Keep heater wire exit clear.',
'7. Hole locations are basic nominal values.',
'   No pin-fit tolerance has been specified.',
'8. Part geometry matches saved Rev E CAD.'])
txt(835,330,'BOTTOM MOUNTING HOLE PATTERN',11,True)
txt(835,309,'4X M3 x 0.5 - 6H',10,True);txt(835,294,'FULL THREAD DEPTH .2362 [6]',10)
txt(835,279,'X = +/- .3740 [9.5]',10);txt(835,264,'Y = +/- .3740 [9.5]',10)
c.showPage()

# UPPER BLOCK
title('UPPER ALUMINUM BLOCK',2)
x,y=95,432;rect(x,y,25.4,25.4)
P=[(-8.660254,5),(8.660254,5),(0,-10)];R=[(8.660254,-5),(-8.660254,-5),(0,10)]
c.saveState();p=c.beginPath();p.rect(x,y,216,216);c.clipPath(p,stroke=0)
for i,(a,b) in enumerate(P):hole(x+(a+12.7)*S,y+(b+12.7)*S,2.5,True)
for i,(a,b) in enumerate(R):hole(x+(a+12.7)*S,y+(b+12.7)*S,5.8)
c.restoreState()
gap=math.sqrt(2.9**2-2.7**2)*S
c.setStrokeColor(white);line(x+108-gap+.2,y+216,x+108+gap-.2,y+216,1.4);c.setStrokeColor(black)
center(x+108,y+108,115)
for i,(a,b) in enumerate(P):txt(x+(a+12.7)*S+14,y+(b+12.7)*S-4,'P'+str(i+1),9,True)
for i,(a,b) in enumerate(R):txt(x+(a+12.7)*S+25,y+(b+12.7)*S-4,'R'+str(i+1),9,True)
txt(x,y+235,'MOUNTING FACE / VIEW FROM ABOVE',11,True);hd(x,x+216,y-24,y,'1.0000 [25.4]');vd(y,y+216,x-25,x,'1.0000 [25.4]')
txt(x+222,y+103,'+X',9);txt(x+113,y+222,'+Y',9)
line(x-8,y+108,x+224,y+108,.6,[10,3,2,3]);txt(x-19,y+111,'A',9,True);txt(x+226,y+111,'A',9,True)
section(480,470)
x,y=95,145;rect(x,y,25.4,25.4);hole(x+108,y+108,7.9375);txt(x,y+235,'OPPOSITE / SPECIMEN FACE',11,True)
txt(x,y-24,'CENTERED 5/16 FLAT-BOTTOM SEAT; SEE SECTION A-A.',9)
def coordrow(i,p):return [i,f'{p[0]/25.4:+.4f}',f'{p[1]/25.4:+.4f}',f'{p[0]:+.5f}, {p[1]:+.5f}']
txt(450,397,'P1-P3: M3 x 0.5 - 6H; FULL THREAD .2362 [6] DEEP',10,True)
table(450,385,['HOLE','X (in)','Y (in)','X, Y [mm]'],[coordrow('P'+str(i+1),p) for i,p in enumerate(P)],[46,73,73,132])
txt(450,270,'R1-R3: DIA .2283 [5.8]; RELIEF .1260 [3.2] DEEP',10,True)
table(450,258,['HOLE','X (in)','Y (in)','X, Y [mm]'],[coordrow('R'+str(i+1),p) for i,p in enumerate(R)],[46,73,73,132])
txt(450,146,'ALL SIX CENTERS ON DIA .7874 [20] PCD.',9,True)
txt(450,132,'X / Y TABLE ORIGIN: MOUNTING-FACE CENTER.',9)
txt(450,118,'CLOCKING SHOWN AS INSTALLED; +Y UP, +X RIGHT.',9)
notes(['1. Blank: 1.000 x 1.000 x .700 in.',
'2. Pin seat is FLAT BOTTOM; no drill cone.',
'   DIA .3125 [7.9375], depth .2559 [6.5].',
'   Final specimen fit is set during lathe fitting.',
'3. P1-P3: tap drill DIA .0984 [2.5 mm].',
'   Thread: M3 x 0.5 - 6H.',
'   Depth is FULL usable thread depth.',
'   Allow drill point and tap lead beyond',
'   full threads; do not break through.',
'4. R1-R3 are flat-bottom screw reliefs.',
'   All P and R holes enter mounting face.',
'5. R3 intentionally opens to +Y edge',
'   by .0079 [0.2 mm]; preserve this relief.',
'6. P and R patterns alternate at 60 deg.',
'   Use coordinate tables for clocking.',
'7. Preserve mounting and pin-contact faces.',
'8. Part geometry matches saved Rev E CAD.'])
c.showPage();c.save()
r=PdfReader(pdf);assert len(r.pages)==2
for i,name in enumerate(['Lower_Block_Drawing.pdf','Upper_Block_Drawing.pdf']):
 w=PdfWriter();w.add_page(r.pages[i]);w.write(os.path.join(O,name))
print(pdf)
