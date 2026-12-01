"""Exact analytic STEP sheet solids and R12 DXFs; no external CAD dependency.
Unchanged Rev F solids and assembly structure are retained verbatim.
Kernel import and all-pair collision checks are separately performed by ME315_RevG.py.
"""
from pathlib import Path
import re,json,math,collections,shutil,hashlib,zipfile
BASE=Path(__file__).resolve().parents[1];OUT=BASE/'results/ME315_RevG'
cfg=json.loads((OUT/'profiles.json').read_text());S=cfg['sheet_mm'];Y=cfg['front_y'];SX=cfg['side_x']
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,b):return tuple(x*b for x in a)
def sub(a,b):return add(a,mul(b,-1))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return math.sqrt(sum(x*x for x in a))
def unit(a):return mul(a,1/norm(a))
def line(a,b):return {'a':tuple(a),'b':tuple(b),'kind':'line'}
def arc(a,b,c,r,ccw):return {'a':tuple(a),'b':tuple(b),'kind':'arc','c':tuple(c),'r':r,'ccw':ccw}
def reverse(loop):
 return [{**e,'a':e['b'],'b':e['a'],**({'ccw':not e['ccw']} if e['kind']=='arc' else {})} for e in reversed(loop)]
def polygon(ps):return [line(a,b) for a,b in zip(ps,ps[1:]+ps[:1])]
def loop_area(loop):
 area=0
 for e in loop:
  x,y=e['a'];u,v=e['b']
  if e['kind']=='line':area+=(x*v-u*y)/2
  else:
   cx,cy=e['c'];r=e['r'];a=math.atan2(y-cy,x-cx);b=math.atan2(v-cy,u-cx)
   d=(b-a)%(2*math.pi) if e['ccw'] else -((a-b)%(2*math.pi));b=a+d
   area+=(r*cx*(math.sin(b)-math.sin(a))+r*cy*(math.cos(a)-math.cos(b))+r*r*d)/2
 return area
def contours(key):
 p=cfg['profiles'][key];outer=polygon(p['outer']['points'])
 if key=='Upper':
  w=p['cable_relief']['half_width'];r=p['holes'][0]['radius'];h=-math.sqrt(r*r-w*w)
  a=cfg['main_half_width'];b=cfg['main_half_length']
  outer=[line((-a,-b),(-w,-b)),line((-w,-b),(-w,h)),arc((-w,h),(w,h),(0,0),r,False),line((w,h),(w,-b)),line((w,-b),(a,-b))]+outer[1:]
 holes=[]
 for obj in ([] if key=='Upper' else p['holes']):
  if obj['type']=='circle':
   x,y=obj['center'];r=obj['radius']
   loop=[arc((x+r,y),(x-r,y),(x,y),r,False),arc((x-r,y),(x+r,y),(x,y),r,False)]
  else:
   loop=polygon(obj['points'])
   if loop_area(loop)>0:loop=reverse(loop)
  holes.append(loop)
 assert loop_area(outer)>0,key
 return [outer]+holes

class STEP:
 def __init__(self,text):
  self.header=text.split('DATA;')[0]+'DATA;\n'
  self.e={int(n):s for n,s in re.findall(r'#(\d+)\s*=\s*(.*?);',text,re.S)}
  self.n=max(self.e)+1;self.shells=[]
 def new(self,s):n=self.n;self.n+=1;self.e[n]=s;return n
 def xyz(self,p):return '('+','.join(format(x,'.14g') if abs(x)>1e-12 else '0.' for x in p)+')'
 def point(self,p):return self.new("CARTESIAN_POINT('',"+self.xyz(p)+')')
 def direction(self,p):return self.new("DIRECTION('',"+self.xyz(unit(p))+')')
 def axis(self,p,n,u):return self.new("AXIS2_PLACEMENT_3D('',#%d,#%d,#%d)"%(self.point(p),self.direction(n),self.direction(u)))
 def plane(self,p,n,u):return self.new("PLANE('',#%d)"%self.axis(p,n,u))
 def oe(self,n,forward=True):return self.new("ORIENTED_EDGE('',*,*,#%d,.%s.)"%(n,'T' if forward else 'F'))
 def extrude(self,key,origin,U,V,N,solid_id):
  loops=contours(key);vp={};edges=[];faces=[];edge_use=collections.Counter();oriented_use=collections.defaultdict(list)
  def world(p,z):return add(origin,add(mul(U,p[0]),add(mul(V,p[1]),mul(N,z))))
  def vertex(p,z):
   k=tuple(round(x,10) for x in (*p,z))
   if k not in vp:vp[k]=self.new("VERTEX_POINT('',#%d)"%self.point(world(p,z)))
   return vp[k]
  def straight(p,z,q,w):
   a=world(p,z);b=world(q,w);d=sub(b,a)
   vec=self.new("VECTOR('',#%d,%.14g)"%(self.direction(d),norm(d)))
   geom=self.new("LINE('',#%d,#%d)"%(self.point(a),vec))
   n=self.new("EDGE_CURVE('',#%d,#%d,#%d,.T.)"%(vertex(p,z),vertex(q,w),geom));edges.append(n);return n
  vertical={}
  def vert(p):
   k=tuple(round(x,10) for x in p)
   if k not in vertical:vertical[k]=straight(p,0,p,S)
   return vertical[k]
  def edge(e,z):
   if e['kind']=='line':return straight(e['a'],z,e['b'],z)
   ax=self.axis(world(e['c'],z),N,U)
   geom=self.new("CIRCLE('',#%d,%.14g)"%(ax,e['r']))
   n=self.new("EDGE_CURVE('',#%d,#%d,#%d,.%s.)"%(vertex(e['a'],z),vertex(e['b'],z),geom,'T' if e['ccw'] else 'F'))
   edges.append(n);return n
  def bound(uses,outer=True):
   for eid,sense in uses:edge_use[eid]+=1;oriented_use[eid].append(sense)
   oes=[self.oe(n,f) for n,f in uses]
   loop=self.new("EDGE_LOOP('',("+','.join('#%d'%n for n in oes)+'))')
   return self.new(("FACE_OUTER_BOUND" if outer else 'FACE_BOUND')+"('',#%d,.T.)"%loop)
  def face(bounds,surf,sense=True):
   f=self.new("ADVANCED_FACE('',("+','.join('#%d'%n for n in bounds)+"),#%d,.%s.)"%(surf,'T' if sense else 'F'));faces.append(f)
  bnds=[];tbnds=[]
  for li,loop in enumerate(loops):
   lower=[edge(e,0) for e in loop];upper=[edge(e,S) for e in loop]
   bnds.append(bound([(n,False) for n in reversed(lower)],li==0));tbnds.append(bound([(n,True) for n in upper],li==0))
   for e,lo,hi in zip(loop,lower,upper):
    b=bound([(lo,True),(vert(e['b']),True),(hi,False),(vert(e['a']),False)])
    if e['kind']=='line':
     tangent=unit(sub(world(e['b'],0),world(e['a'],0)));out=cross(tangent,N)
     surf=self.plane(world(e['a'],0),out,tangent);face([b],surf)
    else:
     surf=self.new("CYLINDRICAL_SURFACE('',#%d,%.14g)"%(self.axis(world(e['c'],0),N,U),e['r']))
     face([b],surf,e['ccw'])
  face(bnds,self.plane(origin,mul(N,-1),U));face(tbnds,self.plane(add(origin,mul(N,S)),N,U))
  shell=self.new("CLOSED_SHELL('',("+','.join('#%d'%n for n in faces)+'))')
  self.e[solid_id]="MANIFOLD_SOLID_BREP('Rev G %s sheet',#%d)"%(key,shell)
  assert all(n==2 for n in edge_use.values()),key
  assert all(sorted(a)==[False,True] for a in oriented_use.values()),key
  holes=len(loops)-1;euler=len(vp)-len(edges)+len(faces)-2*holes
  # Faces with holes subtract a further loop from the cell complex Euler count.
  assert euler==2-2*holes,(key,euler,len(vp),len(edges),len(faces),holes)
  area=sum(loop_area(a) for a in loops);assert area>0
  row={'part':key,'faces':len(faces),'vertices':len(vp),'edges':len(edges),'holes':holes,'edge_uses_opposed':True,'closed_shell':True,'euler_characteristic':euler,'area_mm2':area,'volume_mm3':area*S}
  self.shells.append(row);return row
 def shift_placement(self,placement,dy):
  pref=int(re.findall(r'#(\d+)',self.e[placement])[0]);s=self.e[pref]
  p=[float(v) for v in re.search(r',\((.*?)\)',s,re.S).group(1).split(',')];p[1]+=dy
  newp=self.point(p);self.e[placement]=self.e[placement].replace('#'+str(pref)+',','#'+str(newp)+',',1)
 def save(self,path):
  refs={int(x) for s in self.e.values() for x in re.findall(r'#(\d+)',s)}
  assert refs.issubset(self.e.keys()),refs-set(self.e)
  header=self.header.replace('ME315_Contact_Rig_V2_RevF.step','ME315_Contact_Rig_V2_RevG.step').replace('ST-DEVELOPER v20.2','ME315 exact BREP revision exporter').replace('Autodesk Translation Framework v15.17.0.0','Rev G profiles with retained Rev F assembly solids')
  path.write_text(header+'\n'.join('#%d=%s;'%(n,s) for n,s in self.e.items())+'\nENDSEC;\nEND-ISO-10303-21;\n',encoding='ascii')

src=BASE/'results/ME315_RevF/ME315_Contact_Rig_V2_RevF.step'
step=STEP(src.read_text())
step.extrude('Side',(-SX-S,0,0),(0,1,0),(0,0,1),(1,0,0),276)
step.extrude('Side',(SX,0,0),(0,1,0),(0,0,1),(1,0,0),277)
step.extrude('Front',(0,-Y,0),(1,0,0),(0,0,1),(0,-1,0),278)
step.extrude('Rear',(0,Y+S,0),(1,0,0),(0,0,1),(0,-1,0),279)
step.extrude('Lower',(0,0,0),(1,0,0),(0,1,0),(0,0,1),304)
step.extrude('Upper',(0,0,0),(1,0,0),(0,1,0),(0,0,1),305)
# Existing STEP component order: corner hardware indices 15..30. Each has an
# independent placement. Translate screws and nuts with the narrowed frame.
for i in range(15,31):
 product=step.e[19168+i]
 sign=-1 if ' front ' in product else 1
 step.shift_placement(12486+i,sign*(Y-15.5))
renames={'Left hexagonal side plate - 1-16 aluminum':'Left side plate - Rev G - upper and lower tabs','Right hexagonal side plate - 1-16 aluminum':'Right side plate - Rev G - upper and lower tabs','Front narrowed window frame - 1-16 aluminum':'Front guide frame - Rev G','Rear narrowed window frame - 1-16 aluminum':'Rear guide frame - Rev G','Rev F lower rectangular support plate - no screw holes':'Lower support plate - Rev G','Rev F upper rectangular locator plate - diameter 25.4':'Upper locator plate - Rev G'}
for n,s in list(step.e.items()):
 for a,b in renames.items():s=s.replace(a,b)
 step.e[n]=s
step.e[19167]=step.e[19167].replace('(Unsaved)','ME315 Contact Rig V2 Rev G')
assembly=OUT/'ME315_Contact_Rig_V2_RevG.step';step.save(assembly)

def write_dxf(key,name):
 pairs=[]
 def put(*a):pairs.extend(zip(a[::2],a[1::2]))
 def section(n):put(0,'SECTION',2,n)
 section('HEADER');put(9,'$ACADVER',1,'AC1009',9,'$INSUNITS',70,1,9,'$MEASUREMENT',70,0,9,'$LUNITS',70,2,9,'$LUPREC',70,8);put(0,'ENDSEC')
 section('TABLES');put(0,'TABLE',2,'LTYPE',70,1,0,'LTYPE',2,'CONTINUOUS',70,0,3,'Solid line',72,65,73,0,40,0,0,'ENDTAB',0,'TABLE',2,'LAYER',70,2)
 for layer in ('0','CUT'):put(0,'LAYER',2,layer,70,0,62,7,6,'CONTINUOUS')
 put(0,'ENDTAB',0,'ENDSEC');section('BLOCKS');put(0,'ENDSEC');section('ENTITIES')
 loops=contours(key);ends=[]
 for loop in loops:
  for e in loop:ends.extend([e['a'],e['b']])
 x0=min(x for x,y in ends);y0=min(y for x,y in ends)
 def xy(p):return ((p[0]-x0)/25.4,(p[1]-y0)/25.4)
 for loop in loops:
  for e in loop:
   if e['kind']=='line':
    a,b=xy(e['a']),xy(e['b']);put(0,'LINE',8,'CUT',10,a[0],20,a[1],30,0,11,b[0],21,b[1],31,0)
   else:
    c=xy(e['c']);a=math.degrees(math.atan2(e['a'][1]-e['c'][1],e['a'][0]-e['c'][0]))%360;b=math.degrees(math.atan2(e['b'][1]-e['c'][1],e['b'][0]-e['c'][0]))%360
    if not e['ccw']:a,b=b,a
    put(0,'ARC',8,'CUT',10,c[0],20,c[1],30,0,40,e['r']/25.4,50,a,51,b)
 put(0,'ENDSEC',0,'EOF')
 d=OUT/'DXF_inches';d.mkdir(exist_ok=True)
 path=d/(name+'.dxf');path.write_bytes(('\r\n'.join(str(k)+'\r\n'+(format(v,'.12g') if isinstance(v,float) else str(v)) for k,v in pairs)+'\r\n').encode('ascii'))
 # Independent parse of written entities and endpoint degrees.
 ls=path.read_text().splitlines();ps=list(zip(ls[::2],ls[1::2]));entities=[];e=None;section=None
 for i,(code,value) in enumerate(ps):
  if code=='0' and value=='SECTION':section=ps[i+1][1]
  if code=='0' and value=='ENDSEC':
   if e:entities.append(e);e=None
   section=None
  if section!='ENTITIES':continue
  if code=='0':
   if e:entities.append(e)
   e={'type':value}
  elif e is not None:e[code]=value
 endpoint=collections.Counter()
 entities=[e for e in entities if e['type'] in ('LINE','ARC')]
 for e in entities:
  if e['type']=='LINE':points=[(float(e['10']),float(e['20'])),(float(e['11']),float(e['21']))]
  else:
   x,y,r=float(e['10']),float(e['20']),float(e['40']);points=[(x+r*math.cos(math.radians(float(e[k]))),y+r*math.sin(math.radians(float(e[k])))) for k in ('50','51')]
  for p in points:endpoint[tuple(round(x,7) for x in p)]+=1
 assert all(v==2 for v in endpoint.values()),(name,endpoint)
 return {'file':path.name,'units':'inches','entity_count':len(entities),'contours_closed':True}
dxf=[]
for key,name in [('Side','Left_side_plate_RevG'),('Side','Right_side_plate_RevG'),('Front','Front_guide_frame_RevG'),('Rear','Rear_guide_frame_RevG'),('Lower','Lower_support_plate_RevG'),('Upper','Upper_locator_plate_RevG')]:dxf.append(write_dxf(key,name))
# The base has not changed; keep the already repaired, inch DXF exactly.
base_dxf=list((BASE/'results/ME315_DXF_Repair/R12_inches').glob('Bottom*.dxf'))
if not base_dxf:base_dxf=list((BASE/'results/ME315_RevF/DXF_inches').glob('Bottom*.dxf'))
assert len(base_dxf)==1,base_dxf
shutil.copy2(base_dxf[0],OUT/'DXF_inches/Bottom_mounting_plate_unchanged.dxf')
report={'status':'exchange_files_generated','kernel_import_verified':False,'full_solid_interference_verified':False,'source_step_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'assembly_step_sha256':hashlib.sha256(assembly.read_bytes()).hexdigest(),'new_sheet_topology':step.shells,'dxf_checks':dxf,'retained_visible_components':33,'notes':['STEP shell topology, reference integrity, and DXF closed contours checked.','Complete Fusion import and all-pair collision checks have not run in this session.','Run ME315_RevG.py to perform kernel checks at 0, 0.5, 1, 2, and 4 mm opening before fabrication.']}
(OUT/'exchange_validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'assembly':str(assembly),'sheet_solids':len(step.shells),'DXF_files':len(dxf)+1,'kernel_verified':False},indent=2))
