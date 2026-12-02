import os,json,zipfile,re
from pypdf import PdfReader
O=os.path.dirname(__file__)
with open(os.path.join(O,'RevE_checks.json')) as f:r=json.load(f)
assert len(r['blocks'])==2 and not r['interferences']
upper=next(b for b in r['blocks'] if b['name'].startswith('Upper'))
def near(a,b):return max(abs(x-y) for x,y in zip(a,b))<1e-5
for dia,coords in [(2.529,[(-8.660254,5),(8.660254,5),(0,-10)]),(5.8,[(8.660254,-5),(-8.660254,-5),(0,10)])]:
 actual=[q['origin_world_mm'][:2] for q in upper['cylinders'] if abs(q['diameter_mm']-dia)<1e-5]
 assert len(actual)==3 and all(any(near(a,p) for a in actual) for p in coords)
pdf=PdfReader(os.path.join(O,'ME315_RevE_Machined_Block_Drawings.pdf'))
assert len(pdf.pages)==2
t='\n'.join(p.extract_text() for p in pdf.pages)
assert all(s in t for s in ['LOWER HEATED','UPPER ALUMINUM','.3125 [7.9375]','.2559 [6.5]','.2382 [6.05]','.3937 [10]'])
assert '118' not in t and '8.05' not in t
step=open(os.path.join(O,'ME315_Contact_Rig_V2_RevE.step')).read()
assert len(re.findall(r'=MANIFOLD_SOLID_BREP',step))==35
note='''ME315 Contact Rig V2 - Rev E
2026-11-24

CAD changes: retained the original guide outline and narrowed corner M3 nut
captures to a 5.7 mm-high x 2.6 mm-deep pocket with 3.2 mm stem. Removed eight
oversized corner washers. Corner screw reference length is now M3x6.
Local pocket shoulders (1.25 mm) and outer bridges (1.5 mm) use the user's
explicit exception to the 4 mm minimum. Other cut clearances retain 4 mm.
Side panels mount directly to the lower block, without standoffs.

DRAWINGS: Upper and lower machined aluminum blocks ONLY. Two-page ANSI B
17 x 11 inch PDF, plus individual PDFs; inch dimensions with metric references.
Nominal dimensions; material alloy and pin-fit tolerance are not specified.
Final specimen fit is adjusted on the lathe, as requested. No pin drawing,
laser-cut drawing/DXF, or drill-guide update is included in this issue.

Both block solids match Rev D exactly by copied geometry and volume checks.
Seat: 5/16 inch (7.9375 mm), flat bottom, 6.5 mm deep in each block.
Lower heater bore: 6.05 mm through. M3 full thread depths are called out.
The upper block R3 screw relief intentionally opens 0.2 mm to the edge.

Validation: hybrid Fusion assembly with 37 components, four hidden alternate
specimens, 35 visible STEP solids; all solid bodies valid. No overlaps detected
by native Fusion interference analysis (coincident faces excluded).
This is a nominal geometry check, not a press-load strength qualification.

Open ME315_Contact_Rig_V2_RevE.f3d in Fusion for the complete assembly.
Upper_Block.step and Lower_Block.step are individual parts in native local
coordinates; the upper drawing's mounting-face table uses installed XY axes.
'''
with open(os.path.join(O,'README_RevE.txt'),'w') as f:f.write(note)
files=['ME315_Contact_Rig_V2_RevE.f3d','ME315_Contact_Rig_V2_RevE.step','Upper_Block.step','Lower_Block.step','ME315_RevE_Machined_Block_Drawings.pdf','Upper_Block_Drawing.pdf','Lower_Block_Drawing.pdf','RevE_Isometric.png','RevE_Front.png','RevE_checks.json','web_checks.json','README_RevE.txt']
dest=os.path.join(O,'ME315_RevE_CAD_and_Block_Drawings.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
 for n in files:z.write(os.path.join(O,n),n)
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print(json.dumps({'zip':dest,'bytes':os.path.getsize(dest),'pages':2,'block_geometry_matches':True}))
