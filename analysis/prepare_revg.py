"""Prepare Rev G profiles and Fusion build inputs; all model dimensions in mm."""
from pathlib import Path
import json, math, shutil, zipfile, hashlib
BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'results/ME315_RevG'
OUT.mkdir(parents=True,exist_ok=True)
S=1.5875; Y=12.9; SX=12.7; CX=SX+S/2; FH=120.1
TABS=[(4.2,10.2),(110.0,116.0)]
STROKE=4.0; ZS=[65.56,83.56]; A=12.5; B=16.5; TY=9.8; TX=16.7
def poly(p):return {'type':'polygon','points':p}
def rect(a,b,c,d):return poly([[a,c],[b,c],[b,d],[a,d]])
def circle(x,y,d):return {'type':'circle','center':[x,y],'radius':d/2}
def mirror_edge(edge):return poly(edge+[[-u,v] for u,v in reversed(edge)])
# Two tabs per side-to-front/rear edge, with the existing M3 nut pockets.
edge=[[Y,0],[Y,4.2],[Y+4,4.2],[Y+4,10.2],[Y,10.2]]
for z in (24.6,104.2):
 edge += [[Y,z-1.6],[Y-1.5,z-1.6],[Y-1.5,z-2.85],[Y-4.1,z-2.85],
          [Y-4.1,z-1.6],[Y-5,z-1.6],[Y-5,z+1.6],[Y-4.1,z+1.6],
          [Y-4.1,z+2.85],[Y-1.5,z+2.85],[Y-1.5,z+1.6],[Y,z+1.6]]
edge += [[Y,110],[Y+4,110],[Y+4,116],[Y,116],[Y,FH]]
sideholes=[circle(y,10,3.4) for y in (-6,6)]
sideholes += [rect(-TY-.1,TY+.1,z-.1,z+S+STROKE+.1) for z in ZS]
for y,z in [(y,z) for z in (36.4,44.4,52.4) for y in (-6.5,6.5)]+[(0,100),(0,108)]:
 sideholes.append(poly([[y,z-2],[y+2.75,z-1],[y+2.75,z+1],[y,z+2],[y-2.75,z+1],[y-2.75,z-1]]))
side={'outer':mirror_edge(edge),'holes':sideholes}
fh=[poly([[-7.5,17],[7.5,17],[7.5,31],[12.5,31],[12.5,47.1],[-12.5,47.1],[-12.5,31],[-7.5,31]]),rect(-8.5,8.5,51.1,61.46)]
for x in (-CX,CX):
 for z in (24.6,104.2):fh.append(circle(x,z,3.4))
 for z0,z1 in TABS:fh.append(rect(x-(S+.2)/2,x+(S+.2)/2,z0-.1,z1+.1))
low,high=ZS; l0=low-.1;l1=low+S+STROKE+.1;u0=high-.1;u1=high+S+STROKE+.1
# Front cable channel joins the two plate-guide windows without widening their locating edges.
frontguide=poly([[-A-.1,l0],[A+.1,l0],[A+.1,l1],[4,l1],[4,u0],[A+.1,u0],
                 [A+.1,u1],[-A-.1,u1],[-A-.1,u0],[-4,u0],[-4,l1],[-A-.1,l1]])
front={'outer':poly([[-20,0],[-4.5,0],[-4.5,8],[4.5,8],[4.5,0],[20,0],[20,FH],[-20,FH]]),'holes':fh+[frontguide]}
rear={'outer':rect(-20,20,0,FH),'holes':fh+[rect(-A-.1,A+.1,l0,l1),rect(-A-.1,A+.1,u0,u1)]}
plate=poly([[-A,-B],[A,-B],[A,-TY],[TX,-TY],[TX,TY],[A,TY],[A,B],[-A,B],[-A,TY],[-TX,TY],[-TX,-TY],[-A,-TY]])
# Upper locator: subtract a 25.4 mm circle, joined to a 7 mm cable opening.
profiles={'Side':side,'Front':front,'Rear':rear,'Lower':{'outer':plate,'holes':[]},'Upper':{'outer':plate,'holes':[circle(0,0,25.4)],'cable_relief':{'half_width':3.5,'end_y':-11.5}}}
cfg={'revision':'G','sheet_mm':S,'front_y':Y,'side_x':SX,'height':FH,'main_half_width':A,'main_half_length':B,'tab_half_width':TY,'tab_half_span':TX,'plate_z':ZS,'travel_mm':STROKE,'frame_tabs':TABS,'profiles':profiles}
(OUT/'profiles.json').write_text(json.dumps(cfg,indent=2))
source=BASE/'results/ME315_RevF/ME315_Contact_Rig_V2_RevF.f3d'
shutil.copy2(source,OUT/source.name)
# Retain exact original source identity for reproducibility.
(OUT/'source.json').write_text(json.dumps({'file':source.name,'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'library_file_id':'libfile_bcb5fa70abf881918d447b0033f74d13','note':'Source native assembly retained from the current Rev F package.'},indent=2))
print(json.dumps({'output':str(OUT),'cage_mm':[2*SX,2*Y],'slot_lateral_clearance_mm':.2,'top_tabs_mm':TABS[1],'guide_travel_mm':STROKE},indent=2))
