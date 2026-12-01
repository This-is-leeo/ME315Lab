"""Build ME315 V2 inside Fusion's Python console. Dimensions are millimetres.
Run with the original 'first Version' open. Creates a NEW document, leaves V1 intact.
"""
import adsk.core, adsk.fusion, math, os, json, traceback

OUT = r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2'
os.makedirs(OUT, exist_ok=True)
app = adsk.core.Application.get()
ui = app.userInterface
V = adsk.core.ValueInput
P = adsk.core.Point3D
F = adsk.fusion.FeatureOperations
notes=[]
parts=[]
dxf_sketches=[]
def log(s):
    with open(os.path.join(OUT,'build_log.txt'),'a',encoding='utf-8') as h: h.write(s+'\n')
    print(s)

def pt(x,y,z): return P.create(x/10,y/10,z/10)
def vec(x,y,z): return adsk.core.Vector3D.create(x,y,z)
def matrix(z=0,flip=False,turn=False,x=0,y=0):
    m=adsk.core.Matrix3D.create()
    if flip: m.setToRotation(math.pi,vec(1,0,0),pt(0,0,0))
    elif turn: m.setToRotation(math.pi,vec(0,0,1),pt(0,0,0))
    m.translation=vec(x/10,y/10,z/10)
    return m

def newpart(name,placement=None):
    oc=root.occurrences.addNewComponent(placement or adsk.core.Matrix3D.create())
    c=oc.component; c.name=name
    parts.append((oc,c))
    return oc,c

def plane(c,axis,offset):
    base={'z':c.xYConstructionPlane,'x':c.yZConstructionPlane,'y':c.xZConstructionPlane}[axis]
    if abs(offset)<1e-9: return base
    ip=c.constructionPlanes.createInput()
    n=base.geometry.normal
    direction={'x':n.x,'y':n.y,'z':n.z}[axis]
    ip.setByOffset(base,V.createByReal(offset/direction/10))
    pl=c.constructionPlanes.add(ip); pl.isLightBulbOn=False
    return pl

def sketch(c,axis,offset,name):
    sk=c.sketches.add(plane(c,axis,offset)); sk.name=name
    return sk

def poly(sk,pts):
    ls=sk.sketchCurves.sketchLines
    for a,b in zip(pts,pts[1:]+pts[:1]):
        ls.addByTwoPoints(sk.modelToSketchSpace(pt(*a)),sk.modelToSketchSpace(pt(*b)))

def rect(sk,axis,offset,a,b):
    if axis=='z': pts=[(a[0],a[1],offset),(b[0],a[1],offset),(b[0],b[1],offset),(a[0],b[1],offset)]
    elif axis=='x': pts=[(offset,a[0],a[1]),(offset,b[0],a[1]),(offset,b[0],b[1]),(offset,a[0],b[1])]
    else: pts=[(a[0],offset,a[1]),(b[0],offset,a[1]),(b[0],offset,b[1]),(a[0],offset,b[1])]
    poly(sk,pts)

def circle(sk,center,diam):
    return sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(pt(*center)),diam/20)

def extrude(c,sk,distance,name,cut=False,expr=None):
    ex=c.features.extrudeFeatures
    profiles=adsk.core.ObjectCollection.create()
    for p in sk.profiles: profiles.add(p)
    if profiles.count==0: raise RuntimeError('No closed profile: '+sk.name)
    ip=ex.createInput(profiles,F.CutFeatureOperation if cut else F.NewBodyFeatureOperation)
    n=vec(0,0,1); n.transformBy(sk.transform)
    factor=-n.y if abs(n.y)>.9 else (n.x if abs(n.x)>.9 else n.z)
    val=V.createByString(('-( '+expr+' )') if factor<0 else expr) if expr else V.createByReal(distance*factor/10)
    ip.setDistanceExtent(False,val)
    if cut: ip.participantBodies=list(c.bRepBodies)
    feat=ex.add(ip); feat.name=name; sk.isVisible=False
    return feat

def box(c,x0,x1,y0,y1,z0,z1,name,expr=None):
    sk=sketch(c,'z',z0,name+' profile'); rect(sk,'z',z0,(x0,y0),(x1,y1))
    return extrude(c,sk,z1-z0,name,expr=expr).bodies.item(0)

def bore(c,axis,offset,center,d,depth,name):
    sk=sketch(c,axis,offset,name+' position'); circle(sk,center,d)
    return extrude(c,sk,depth,name,cut=True)

def cone_z(c,zbase,ztip,r,name,cut=False):
    sk=sketch(c,'y',0,name+' section')
    poly(sk,[(0,0,ztip),(r,0,zbase),(0,0,zbase)])
    ax=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(pt(0,0,ztip-1)),sk.modelToSketchSpace(pt(0,0,zbase+1)))
    ax.isConstruction=True
    rv=c.features.revolveFeatures
    ip=rv.createInput(sk.profiles.item(0),ax,F.CutFeatureOperation if cut else F.NewBodyFeatureOperation)
    ip.setAngleExtent(False,V.createByString('360 deg'))
    f=rv.add(ip); f.name=name; sk.isVisible=False
    return f

def tap_side(c,side,y,z):
    # Drilled M3 tap hole and a genuine cosmetic thread feature.
    x=side*12.7
    h=bore(c,'x',x,(x,y,z),2.5,-side*8,'M3x0.5 tap drill - 8 mm')
    faces=adsk.core.ObjectCollection.create()
    for f in h.sideFaces:
        if isinstance(f.geometry,adsk.core.Cylinder): faces.add(f)
    try:
        th=c.features.threadFeatures
        ti=th.createThreadInfo(True,'ISO Metric profile','M3x0.5','6H')
        inp=th.createInput(faces,ti); inp.isModeled=False
        tf=th.add(inp); tf.name='M3x0.5 - 6H (tap after drilling)'
    except Exception as err:
        notes.append('M3 cosmetic thread failed; tap-drill geometry present: '+str(err))

def color(c,r,g,b):
    try:
        body=c.bRepBodies.item(0)
        a=design.appearances.addByCopy(body.appearance,c.name+' finish')
        prop=next((a.appearanceProperties.itemById(k) for k in ('opaque_albedo','generic_diffuse','metal_f0') if a.appearanceProperties.itemById(k) and isinstance(a.appearanceProperties.itemById(k),adsk.core.ColorProperty)),None)
        if prop: prop.value=adsk.core.Color.create(r,g,b,255)
        body.appearance=a
    except: pass

def add_temp(c,body,name):
    bf=c.features.baseFeatures.add(); bf.name=name
    bf.startEdit(); b=c.bRepBodies.add(body,bf); bf.finishEdit(); b.name=name
    return b

OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\manufacturing_revb'
PD=os.path.join(OUT,'Print_Guides'); os.makedirs(PD,exist_ok=True)
source=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
folder=source.dataFile.parentFolder
doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
design.designType=adsk.fusion.DesignTypes.ParametricDesignType
design.designIntent=adsk.fusion.DesignIntentTypes.HybridDesignIntentType
root=design.rootComponent
parts=[]; jigs=[]
def cutrect(c,x0,x1,y0,y1,z0,z1,name):
    sk=sketch(c,'z',z0,name); rect(sk,'z',z0,(x0,y0),(x1,y1)); extrude(c,sk,z1-z0,name,cut=True)
def cap(name,w,h,holes,col,row):
    oc,c=newpart(name,matrix(x=col*45,y=row*45))
    # Block seats on z=8; push against the X=0 and Y=0 inner datum walls.
    box(c,-4,w+.3+4,-4,h+.3+4,0,20,'Cap blank')
    cutrect(c,0,w+.3,0,h+.3,8,20,'Open block-locating socket')
    # Two shallow external corner grooves identify the X0/Y0 datum corner.
    cutrect(c,-4,-2,-4,1,17,20,'Datum corner marker')
    for x,y,diam in holes: bore(c,'z',0,(x,y,0),diam,8,'Printed spotting guide - '+str(diam)+' mm')
    color(c,65+col*35,155,160+row*25)
    jigs.append({'file':name,'kind':'block cap','block_face_mm':[w,h],'socket_mm':[w+.3,h+.3],'plate_thickness_mm':8,'socket_depth_mm':12,'holes_mm':holes,'print_bbox_mm':[w+8.3,h+8.3,20]})
    return c
cap('J1_Pin_Seat_Guide',25.4,25.4,[(12.7,12.7,8.25)],0,0)
cap('J2_Four_M3_Holes_Guide',25.4,25.4,[(x,y,2.7) for x in (3.2,22.2) for y in (3.2,22.2)],1,0)
with open(os.path.join(OUT,'checks','source_geometry.json')) as h: src=json.load(h)
up=next(c for c in src['components'] if c['name']=='Upper aluminum block')
relief=[(f['origin_mm'][0]+12.7,f['origin_mm'][1]+12.7,6.0) for f in up['bodies'][0]['cylinders'] if abs(f['diameter_mm']-5.8)<.01]
assert len(relief)==3
cap('J3_Load_Cell_Relief_Guide',25.4,25.4,relief,2,0)
cap('J4_Heater_Bore_Guide',25.4,17.78,[(12.7,4,6.25)],0,1)
cap('J5_Side_M3_Holes_Guide',25.4,17.78,[(4.7,10,2.7),(20.7,10,2.7)],1,1)

oc,c=newpart('J6_Pin_TC_V_Block',matrix(x=90,y=45))
box(c,-14,14,0,32,0,15,'V-block and integral contact-face stop')
cutrect(c,-14,14,3,32,10,15,'Open upper channel; retain end stop')
sk=sketch(c,'y',3,'90 degree V groove')
poly(sk,[(-6,3,10),(0,3,4),(6,3,10)])
extrude(c,sk,-29,'V-groove cut',cut=True)
for x in (-10,10):
    for y in (8,24): bore(c,'z',10,(x,y,10),2.5,-8,'M3 mounting tap pilot - tap after printing')
color(c,85,150,195)
jigs.append({'file':'J6_Pin_TC_V_Block','kind':'pin V block','print_bbox_mm':[28,32,15],'pin_axis_z_mm':4+4*math.sqrt(2),'contact_stop_y_mm':3,'guide_stations_y_mm':[6,11]})

oc,c=newpart('J7_Pin_TC_Guide_Cover',matrix(x=135,y=45))
box(c,-14,14,3,31,0,6,'Cover plate - print this broad face on bed')
for x0,x1 in [(-14,-8),(8,14)]: box(c,x0,x1,3,31,6,10,'Integral mounting foot')
tools=adsk.core.ObjectCollection.create()
for b in list(c.bRepBodies)[1:]: tools.add(b)
ci=c.features.combineFeatures.createInput(c.bRepBodies.item(0),tools); ci.operation=F.JoinFeatureOperation
c.features.combineFeatures.add(ci)
for x in (-10,10):
    for y in (8,24): bore(c,'z',0,(x,y,0),3.4,10,'M3 mounting screw clearance')
for y in (6,11): bore(c,'z',0,(0,y,0),1.7,6,'1.5 mm TC drill spotting guide')
bore(c,'z',0,(0,21,0),2.5,6,'M3 clamp screw tap pilot - tap after printing')
color(c,195,135,75)
jigs.append({'file':'J7_Pin_TC_Guide_Cover','kind':'pin guide cover','print_bbox_mm':[28,28,10],'guide_hole_mm':1.7,'guide_stations_y_mm':[6,11],'assembly':'Invert cover over V block: transform x->-x, z->20-z; feet land at z=10. Pin axis z=9.656854 mm.'})
for oc,c in parts:
    assert c.bRepBodies.count==1,c.name
    assert c.bRepBodies.item(0).isSolid and c.bRepBodies.item(0).isValid,c.name
    c.isOriginFolderLightBulbOn=False
    for p in c.constructionPlanes: p.isLightBulbOn=False
    for s in c.sketches: s.isVisible=False
doc.saveAs('ME315 RevB Drill Guides',folder,'Separate printable spotting guides; not part of hot load-bearing assembly','')
with open(os.path.join(OUT,'checks','jigs.json'),'w') as h: json.dump(jigs,h,indent=2)
print('JIG_GEOMETRY_COMPLETE',len(jigs))
