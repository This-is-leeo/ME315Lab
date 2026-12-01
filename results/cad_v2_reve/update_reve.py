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

OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_reve'
with open(os.path.join(OUT,'profiles.json')) as h:cfg=json.load(h)
S=1.5875;Y=cfg['front_y'];SX=12.7;CX=SX+S/2
parts=[]
source=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev D')
sd=adsk.fusion.Design.cast(source.products.itemByProductType('DesignProductType'))
mgr=adsk.fusion.TemporaryBRepManager.get();records=[]
for o in sd.rootComponent.occurrences:
    if 'corner washer' in o.component.name:continue
    records.append({'name':o.component.name,'placement':o.transform2,'bodies':[mgr.copy(b) for b in o.component.bRepBodies],'vol':sum(b.volume*1000 for b in o.component.bRepBodies)})
assert len(records)==37,len(records)
doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
design.designType=adsk.fusion.DesignTypes.ParametricDesignType
design.designIntent=adsk.fusion.DesignIntentTypes.HybridDesignIntentType
root=design.rootComponent
design.userParameters.add('sheet_thickness',V.createByString('1.5875 mm'),'mm','1-16 inch aluminum')
design.userParameters.add('nut_pocket_height',V.createByString('5.7 mm'),'mm','Local 4 mm web exception authorized')
def mapped(off,u,v):return (off,u,v)
def side_sheet(c,side):
    x=side*SX;data=cfg['profiles']['Side'];sk=sketch(c,'x',x,'Original guide outline with narrow M3 nut captures')
    for obj in [data['outer']]+data['holes']:
        if obj['type']=='circle':circle(sk,(x,*obj['center']),obj['radius']*2)
        else:poly(sk,[(x,u,v) for u,v in obj['points']])
    pr=max(sk.profiles,key=lambda p:p.profileLoops.count)
    ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation);ip.setDistanceExtent(False,V.createByReal(side*S/10))
    c.features.extrudeFeatures.add(ip);sk.isVisible=False
    c.attributes.add('ME315','NutCapture','5.7 mm high x 2.6 mm deep pocket; 3.2 mm stem; no large washer; M3x6 screw. Local webs below 4 mm are intentional.')
def y_cylinder(c,x,y,z,d,dy):
    sk=sketch(c,'y',y,'M3 screw reference');circle(sk,(x,y,z),d)
    ip=c.features.extrudeFeatures.createInput(sk.profiles.item(0),F.NewBodyFeatureOperation)
    normal=vec(0,0,1);normal.transformBy(sk.transform);ip.setDistanceExtent(False,V.createByReal(dy/normal.y/10))
    c.features.extrudeFeatures.add(ip);sk.isVisible=False
for rec in records:
    name=rec['name'];placement=rec['placement']
    if name.endswith('M3 nut reference'):
        end=-1 if ' front ' in name else 1
        # Move the existing standard nut into the snug pocket, without a washer.
        t=placement.translation;t.y+=end*(14-(Y-4.025-S))/10;placement.translation=t
    if name.endswith('M3x10 screw reference'):name=name.replace('M3x10','M3x6')
    oc,c=newpart(name,placement)
    if 'hexagonal side plate' in name:
        side_sheet(c,-1 if name.startswith('Left') else 1);color(c,105,137,158)
    elif name.endswith('M3x6 screw reference'):
        side=-1 if name.startswith('L') else 1;end=-1 if ' front ' in name else 1;z=104.2 if '104.2' in name else 24.6
        xx=side*CX;yy=end*(Y+S)
        y_cylinder(c,xx,yy,z,3,-end*6);y_cylinder(c,xx,yy,z,5.5,end*3)
        tools=adsk.core.ObjectCollection.create();tools.add(c.bRepBodies.item(1))
        ci=c.features.combineFeatures.createInput(c.bRepBodies.item(0),tools);ci.operation=F.JoinFeatureOperation;c.features.combineFeatures.add(ci);color(c,110,115,120)
    else:
        for i,b in enumerate(rec['bodies']):add_temp(c,b,name+' geometry '+str(i+1))
        if 'brass specimen' in name:color(c,196,148,54)
        elif 'steel specimen' in name:color(c,105,115,125)
        elif 'aluminum specimen' in name or name.endswith('aluminum block'):color(c,195,200,205)
        elif 'load cell' in name:color(c,150,155,160)
        elif 'plate - 1-16' in name or 'window frame' in name:color(c,145,165,181)
        elif 'heater' in name:color(c,120,120,125)
        else:color(c,110,115,120)
        assert abs(sum(b.volume*1000 for b in c.bRepBodies)-rec['vol'])<1e-6,(name,'copied geometry changed')
    assert all(b.isValid and b.isSolid for b in c.bRepBodies),name
    assert c.bRepBodies.count==(3 if name=='Original heater cartridge and leads' else 1),(name,c.bRepBodies.count)
    oc.isLightBulbOn=not ('steel specimen' in name or 'aluminum specimen' in name)
    c.isOriginFolderLightBulbOn=False
    for sk in c.sketches:sk.isVisible=False
    for pl in c.constructionPlanes:pl.isLightBulbOn=False
uppernames=('Upper aluminum block','Upper brass specimen - nominal 8 mm','Load-cell mounting plate - 1-16 aluminum','Existing load cell - upper taps represented','Sliding press plate - 1-16 aluminum')
upper=adsk.core.ObjectCollection.create()
for oc,c in parts:
    if c.name in uppernames:upper.add(oc)
    elif oc.isLightBulbOn:oc.isGrounded=True
root.rigidGroups.add(upper,True).name='Upper compression stack'
a=next(o for o,c in parts if c.name=='Sliding press plate - 1-16 aluminum');b=next(o for o,c in parts if c.name=='Right hexagonal side plate - 1-16 aluminum')
geom=adsk.fusion.JointGeometry.createByPoint(a.bRepBodies.item(0).vertices.item(0));ji=root.asBuiltJoints.createInput(a,b,geom);ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
j=root.asBuiltJoints.add(ji);j.name='Vertical guided compression';j.isLightBulbOn=False
j.jointMotion.slideLimits.minimumValue=-.6;j.jointMotion.slideLimits.maximumValue=.6;j.jointMotion.slideLimits.isMinimumValueEnabled=True;j.jointMotion.slideLimits.isMaximumValueEnabled=True
doc.saveAs('ME315 Contact Rig V2 Rev E',source.dataFile.parentFolder,'Narrow M3 nut captures, no large corner washers; machined blocks unchanged','')
print('REV_E_GEOMETRY_COMPLETE',root.occurrences.count)
