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
assert not any('block guide pad' in o.component.name for o in root.occurrences), 'Guides already added'
S=3.175
for front in (True,False):
    side=-1 if front else 1
    y=side*16
    c=next(o.component for o in root.occurrences if o.component.name==('Front window frame - 1-8 aluminum' if front else 'Rear window frame - 1-8 aluminum'))
    sk=sketch(c,'y',y,'Upper block retaining crossbar')
    rect(sk,'y',y,(-18,53),(18,61))
    ip=c.features.extrudeFeatures.createInput(sk.profiles.item(0),F.JoinFeatureOperation)
    n=vec(0,0,1); n.transformBy(sk.transform)
    ip.setDistanceExtent(False,V.createByReal(side*S/n.y/10))
    f=c.features.extrudeFeatures.add(ip); f.name='Upper block guide retaining crossbar'; sk.isVisible=False
    for z in (12,57):
        for x in (-9.5,9.5): bore(c,'y',y,(x,y,z),3.4,-side*S,'M3 guide-pad mounting clearance')
    for lower in (True,False):
        z0=8 if lower else 53
        name=('Front' if front else 'Rear')+(' lower' if lower else ' upper')+' block guide pad - 1-8 aluminum'
        oc,pad=newpart(name)
        box(pad,-12.7,12.7,min(y,y-side*S),max(y,y-side*S),z0,z0+8,'Flat guide pad - 0.125 mm block clearance')
        for x in (-9.5,9.5):
            h=bore(pad,'y',y,(x,y,z0+4),2.5,side*S,'M3x0.5 guide-pad tap drill')
            fs=adsk.core.ObjectCollection.create()
            for face in h.sideFaces:
                if isinstance(face.geometry,adsk.core.Cylinder): fs.add(face)
            th=pad.features.threadFeatures
            ti=th.createThreadInfo(True,'ISO Metric profile','M3x0.5','6H')
            tii=th.createInput(fs,ti); tii.isModeled=False
            th.add(tii).name='M3x0.5 - 6H guide-pad thread'
        color(pad,177,187,198)
        oc.isGrounded=True; pad.isOriginFolderLightBulbOn=False
        for s in pad.sketches: s.isVisible=False
        for p in pad.constructionPlanes: p.isLightBulbOn=False
        pad.attributes.add('ME315','Fasteners','2 x M3x6 socket-head screws through frame into tapped guide pad; no bending')
    # Export a projected finished outline including the added bar and holes.
    face=next(f for f in c.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Plane) and abs(f.geometry.normal.y)>.99 and abs(f.pointOnFace.y*10-y)<1e-5)
    laser=c.sketches.add(face); laser.name='LASER CUT - finished frame with block guide'; laser.isVisible=False
    laser.saveAsDXF(os.path.join(OUT,('Front' if front else 'Rear')+'_window_frame.dxf'))

for o,pad in parts:
    face=next(f for f in pad.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Plane) and abs(f.geometry.normal.y)>.99)
    laser=pad.sketches.add(face); laser.name='LASER CUT - guide pad with 2.5 mm tap holes'; laser.isVisible=False
    laser.saveAsDXF(os.path.join(OUT,pad.name.replace(' - 1-8 aluminum','').replace(' ','_')+'.dxf'))
    for p in pad.constructionPlanes: p.isLightBulbOn=False
design.userParameters.add('front_rear_block_clearance',V.createByString('0.125 mm'),'mm','Each guide pad clears block face by 0.125 mm nominal')
doc.save('Added partial front/rear block retention and flat sheet guide pads')
print('BLOCK_GUIDES_COMPLETE')
