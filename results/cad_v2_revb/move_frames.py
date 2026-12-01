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

OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revb'
doc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
doc.activate(); adsk.doEvents()
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
root=design.rootComponent
ex=design.exportManager
assert ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'RevB_before_inward_frames.f3d')))
for j in list(root.asBuiltJoints):
    if j.name=='Vertical guided compression motion': j.deleteMe()
remove=[]
for o in root.occurrences:
    n=o.component.name
    if 'block guide pad' in n or 'patterned side plate' in n or 'window frame' in n: remove.append(o)
assert len(remove)==8,len(remove)
for o in reversed(remove):
    o.isGrounded=False
    assert o.deleteMe()

S=3.175; Y=12.825; HFRAME=106
def outline(sk,x):
    poly(sk,[(x,-Y,0),(x,Y,0),(x,Y,7),(x,Y+S,7),(x,Y+S,13),(x,Y,13),(x,Y,87),(x,Y+S,87),(x,Y+S,93),(x,Y,93),(x,Y,HFRAME),(x,-Y,HFRAME),(x,-Y,93),(x,-Y-S,93),(x,-Y-S,87),(x,-Y,87),(x,-Y,13),(x,-Y-S,13),(x,-Y-S,7),(x,-Y,7)])
def nutslot(sk,x,s,z):
    # M3 nut pocket sits above the lower block and above the moving slider.
    poly(sk,[(x,s*Y,z-1.6),(x,s*(Y-.5),z-1.6),(x,s*(Y-.5),z-2.85),(x,s*(Y-3.1),z-2.85),(x,s*(Y-3.1),z-1.6),(x,s*(Y-5),z-1.6),(x,s*(Y-5),z+1.6),(x,s*(Y-3.1),z+1.6),(x,s*(Y-3.1),z+2.85),(x,s*(Y-.5),z+2.85),(x,s*(Y-.5),z+1.6),(x,s*Y,z+1.6)])
for side in (-1,1):
    x=side*13
    oc,c=newpart(('Left' if side<0 else 'Right')+' patterned side plate - 1-8 aluminum')
    sk=sketch(c,'x',x,'Narrow frame side profile - 25.65 mm between guide faces')
    outline(sk,x)
    for y in (-8,8): circle(sk,(x,y,10),3.4)
    for s in (-1,1):
        for z in (22,100): nutslot(sk,x,s,z)
    pr=next(p for p in sk.profiles if p.profileLoops.count>=3)
    ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation)
    ip.setDistanceExtent(False,V.createByReal(side*S/10))
    f=c.features.extrudeFeatures.add(ip); f.name='Narrow flat aluminum side plate'; sk.isVisible=False
    cut=sketch(c,'x',x,'Small hexagonal viewing pattern and slider slot')
    rect(cut,'x',x,(-5.2,80),(5.2,99))
    for z in (30,45,60,73):
        for y in (-6,6): poly(cut,[(x,y,z-5),(x,y+3.5,z-2.5),(x,y+3.5,z+2.5),(x,y,z+5),(x,y-3.5,z+2.5),(x,y-3.5,z-2.5)])
    extrude(c,cut,side*S,'Smaller hexagonal windows',cut=True)
    color(c,108,139,160); oc.isGrounded=True

for front in (True,False):
    y=-Y if front else Y
    oc,c=newpart('Front window frame - 1-8 aluminum' if front else 'Rear window frame - 1-8 aluminum')
    sk=sketch(c,'y',y,'Inward frame - direct block guide, 0.125 mm clearance')
    if front: poly(sk,[(-20,y,0),(-4.5,y,0),(-4.5,y,8),(4.5,y,8),(4.5,y,0),(20,y,0),(20,y,HFRAME),(-20,y,HFRAME)])
    else: rect(sk,'y',y,(-20,0),(20,HFRAME))
    # Retain lower-block face coverage and the upper block's 8 mm guide bar.
    poly(sk,[(-11,y,17),(11,y,17),(11,y,26),(17,y,26),(17,y,53),(-17,y,53),(-17,y,26),(-11,y,26)])
    poly(sk,[(-17,y,61),(17,y,61),(17,y,82),(12.5,y,82),(12.5,y,93),(-12.5,y,93),(-12.5,y,82),(-17,y,82)])
    for x in (-14.5875,14.5875):
        for z in (22,100): circle(sk,(x,y,z),3.4)
        for z in (10,90): rect(sk,'y',y,(x-1.7,z-3.1),(x+1.7,z+3.1))
    pr=next(p for p in sk.profiles if p.profileLoops.count>=10)
    ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation)
    n=vec(0,0,1); n.transformBy(sk.transform)
    ip.setDistanceExtent(False,V.createByReal(((-S if front else S)/n.y)/10))
    f=c.features.extrudeFeatures.add(ip); f.name='Direct block guide and window frame'; sk.isVisible=False
    color(c,148,168,185); oc.isGrounded=True
    c.attributes.add('ME315','Fasteners','4 x M3x8 screws and captive M3 nuts in side plates; corner holes at z=22 and 100 mm')

for o,c in parts:
    c.isOriginFolderLightBulbOn=False
    for p in c.constructionPlanes: p.isLightBulbOn=False
    axis='x' if 'side plate' in c.name else 'y'
    face=max((f for f in c.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Plane) and abs(getattr(f.geometry.normal,axis))>.99),key=lambda f:f.area)
    laser=c.sketches.add(face); laser.name='LASER CUT - inward guide frame'; laser.isVisible=False
    fname=('Left_patterned_side_plate' if c.name.startswith('Left') else 'Right_patterned_side_plate' if c.name.startswith('Right') else 'Front_window_frame' if c.name.startswith('Front') else 'Rear_window_frame')
    laser.saveAsDXF(os.path.join(OUT,fname+'.dxf'))
a=next(o for o in root.occurrences if o.component.name=='Sliding press plate - 1-8 aluminum')
b=next(o for o in root.occurrences if o.component.name=='Right patterned side plate - 1-8 aluminum')
geom=adsk.fusion.JointGeometry.createByPoint(a.bRepBodies.item(0).vertices.item(0))
ji=root.asBuiltJoints.createInput(a,b,geom); ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
j=root.asBuiltJoints.add(ji); j.name='Vertical guided compression motion'
lim=j.jointMotion.slideLimits; lim.minimumValue=-.6; lim.maximumValue=.6
lim.isMinimumValueEnabled=True; lim.isMaximumValueEnabled=True; j.isLightBulbOn=False
design.userParameters.itemByName('frame_height').expression='106 mm'
doc.save('Moved front/rear plates inward 3.175 mm; removed all four added guide pads')
print('INWARD_FRAMES_COMPLETE',root.occurrences.count)
