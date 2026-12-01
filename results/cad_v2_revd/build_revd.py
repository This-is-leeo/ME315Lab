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

OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revd'
with open(os.path.join(OUT,'profiles.json')) as f: cfg=json.load(f)
S=cfg['sheet_mm'];A=cfg['cell_world_holes'];B=cfg['block_world_holes'];Y=cfg['front_y'];SX=cfg['side_x'];CX=SX+S/2
parts=[];notes=[];sheets=[]
def shape(sk,axis,off,obj):
    def p(a,b): return (a,b,off) if axis=='z' else (off,a,b) if axis=='x' else (a,off,b)
    if obj['type']=='circle':circle(sk,p(*obj['center']),obj['radius']*2)
    else:poly(sk,[p(*v) for v in obj['points']])
def sheet(name,key,axis,offset,direction,placement=None):
    oc,c=newpart(name,placement);data=cfg['profiles'][key]
    sk=sketch(c,axis,offset,'Sheet outline - 4 mm minimum ligaments')
    shape(sk,axis,offset,data['outer'])
    for h in data['holes']:shape(sk,axis,offset,h)
    pr=max(sk.profiles,key=lambda p:p.profileLoops.count)
    ex=c.features.extrudeFeatures;ip=ex.createInput(pr,F.NewBodyFeatureOperation)
    n=vec(0,0,1);n.transformBy(sk.transform)
    ip.setDistanceExtent(False,V.createByReal(direction*S/getattr(n,axis)/10))
    ex.add(ip).name='1-16 inch aluminum - '+key;sk.isVisible=False
    c.attributes.add('ME315','SheetThickness_mm',str(S));c.attributes.add('ME315','MinimumWeb_mm','4.0')
    sheets.append(c);color(c,145,165,181)
    return oc,c
def thread_bore(c,axis,offset,center,depth,name):
    hf=bore(c,axis,offset,center,2.5,depth,name)
    fs=adsk.core.ObjectCollection.create()
    for face in hf.sideFaces:
        if isinstance(face.geometry,adsk.core.Cylinder):fs.add(face)
    th=c.features.threadFeatures;ip=th.createInput(fs,th.createThreadInfo(True,'ISO Metric profile','M3x0.5','6H'))
    ip.isModeled=False;th.add(ip).name='M3x0.5 - 6H'
def countersink(c,x,y,z,inward):
    sk=sketch(c,'y',y,'M3 countersink - 90 degrees')
    poly(sk,[(x+1.7,y,z+inward*1.1),(x+2.8,y,z),(x+1.7,y,z)])
    ax=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(pt(x,y,z-3)),sk.modelToSketchSpace(pt(x,y,z+3)));ax.isConstruction=True
    rv=c.features.revolveFeatures;ip=rv.createInput(sk.profiles.item(0),ax,F.CutFeatureOperation)
    ip.setAngleExtent(False,V.createByString('360 deg'));rv.add(ip);sk.isVisible=False
def yextrude(c,sk,dy,operation=F.NewBodyFeatureOperation,annulus=False):
    pr=next(p for p in sk.profiles if p.profileLoops.count==2) if annulus else sk.profiles.item(0)
    ip=c.features.extrudeFeatures.createInput(pr,operation)
    n=vec(0,0,1);n.transformBy(sk.transform);ip.setDistanceExtent(False,V.createByReal(dy/n.y/10))
    f=c.features.extrudeFeatures.add(ip);sk.isVisible=False;return f
def join_all(c):
    if c.bRepBodies.count<2:return
    ts=adsk.core.ObjectCollection.create()
    for b in list(c.bRepBodies)[1:]:ts.add(b)
    ip=c.features.combineFeatures.createInput(c.bRepBodies.item(0),ts);ip.operation=F.JoinFeatureOperation;c.features.combineFeatures.add(ip)
def build():
    global root,design
    log('BEGIN_REV_D_CAD_ONLY')
    source=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev C')
    source.activate();adsk.doEvents()
    sd=adsk.fusion.Design.cast(source.products.itemByProductType('DesignProductType'))
    sd.exportManager.execute(sd.exportManager.createFusionArchiveExportOptions(os.path.join(OUT,'RevC_before_RevD.f3d')))
    mgr=adsk.fusion.TemporaryBRepManager.get()
    src_cell=next(c for c in sd.allComponents if c.name=='Existing load cell - upper taps represented')
    cell=mgr.copy(src_cell.bRepBodies.item(0))
    src_heater=next(c for c in sd.allComponents if c.name=='Original heater cartridge and leads')
    heaters=[mgr.copy(b) for b in src_heater.bRepBodies]
    top_present=sum(1 for f in src_cell.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Cylinder) and 1.2<f.geometry.radius*10<1.6 and abs(f.geometry.axis.z)>.99 and f.boundingBox.maxPoint.z>1.7999)
    folder=source.dataFile.parentFolder
    doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    design.designType=adsk.fusion.DesignTypes.ParametricDesignType
    design.designIntent=adsk.fusion.DesignIntentTypes.HybridDesignIntentType
    root=design.rootComponent
    H=17.78;E=15;TOP=2*H+2*E;ENTRY=H+2*E;CELL=TOP+S;SLIDE=CELL+18
    for name,val in [('sheet_thickness','1.5875 mm'),('minimum_web','4 mm'),('pin_bore','7.9375 mm'),('pin_insertion','6.5 mm'),('pin_exposure','15 mm'),('tc_near','3 mm'),('tc_far','8 mm'),('frame_height','114.5 mm'),('guide_clearance','0.3 mm')]:design.userParameters.add(name,V.createByString(val),'mm','Rev D CAD review dimension')
    for upper in (False,True):
        oc,c=newpart('Upper aluminum block' if upper else 'Lower heated aluminum block',matrix(z=TOP,flip=True) if upper else None)
        box(c,-12.7,12.7,-12.7,12.7,0,H,'Unchanged 1 x 1 x 0.7 inch block')
        bore(c,'z',H,(0,0,H),7.9375,-6.5,'5-16 inch flat-bottom pin seat - 6.5 mm deep')
        if upper:
            for x,y in B:thread_bore(c,'z',0,(x,-y,0),6,'Three relocated top-plate M3 tap drills')
            for x,y in A:bore(c,'z',0,(x,-y,0),5.8,3.2,'Retained load-cell screw-head relief')
        else:
            bore(c,'y',12.7,(0,12.7,4),6.05,25.4,'Unchanged centered heater bore')
            for side in (-1,1):
                for y in (-6,6):thread_bore(c,'x',side*12.7,(side*12.7,y,10),-side*8,'Relocated side M3 tap drill')
            for x in (-9.5,9.5):
                for y in (-9.5,9.5):thread_bore(c,'z',0,(x,y,0),6,'Base attachment M3 tap drill')
        color(c,195,200,205)
    log('Blocks built with flat 5-16 seats')
    brass=[]
    for upper in (False,True):
        oc,c=newpart(('Upper' if upper else 'Lower')+' brass specimen - nominal 8 mm',matrix(z=ENTRY,flip=True) if upper else matrix(z=H))
        sk=sketch(c,'y',0,'Flat-ended specimen - nominal fit shank')
        poly(sk,[(0,0,-6.5),(7.9375/2,0,-6.5),(7.9375/2,0,0),(4,0,0),(4,0,15),(0,0,15)])
        ax=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(pt(0,0,-10)),sk.modelToSketchSpace(pt(0,0,20)));ax.isConstruction=True
        rv=c.features.revolveFeatures;ip=rv.createInput(sk.profiles.item(0),ax,F.NewBodyFeatureOperation);ip.setAngleExtent(False,V.createByString('360 deg'));rv.add(ip);sk.isVisible=False
        for dist in (3,8):bore(c,'y',4 if upper else 0,(0,4 if upper else 0,15-dist),1.5,4,'TC hole '+str(dist)+' mm from contact')
        c.attributes.add('ME315','PinFit','Exposed body nominal 8 mm. Embedded shank shown at nominal bore size for assembly only; lathe fit as needed. No fit tolerance specified.')
        color(c,196,148,54);brass.append((oc,c))
    oc,mp=sheet('Load-cell mounting plate - 1-16 aluminum','Mount','z',0,1,matrix(z=TOP))
    for x,y in B:countersink(mp,x,y,S,-1)
    mp.attributes.add('ME315','Mounting','Three M3 top-block screws alternate with the three original 20 mm PCD load-cell screws; six holes total.')
    oc,lc=newpart('Existing load cell - upper taps represented',matrix(z=CELL,turn=True));add_temp(lc,cell,'Original load cell body')
    if top_present<3:
        for x,y in A:bore(lc,'z',18,(-x,-y,18),3,-7,'Provided upper M3 tap - reference geometry')
    lc.attributes.add('ME315','TopTaps','Three M3 top taps on confirmed 20 mm PCD and same clocking. 7 mm depth is reference only; verify usable depth on actual load cell.')
    color(lc,150,155,160)
    log('Both load-cell mounting patterns included')
    for side in (-1,1):
        oc,c=sheet(('Left' if side<0 else 'Right')+' hexagonal side plate - 1-16 aluminum','Side','x',side*SX,side)
        color(c,105,137,158)
        c.attributes.add('ME315','CornerJoint','Broad access pockets use 11.4 mm OD M3 washers plus standard nuts and M3x10 screws. Hold nut with wrench during assembly.')
    for front in (True,False):
        oc,c=sheet(('Front' if front else 'Rear')+' narrowed window frame - 1-16 aluminum','Front' if front else 'Rear','y',-Y if front else Y,-1 if front else 1)
    for side in (-1,1):
        for y in (-6,6):
            oc,c=newpart(('L' if side<0 else 'R')+' direct block M3x8 screw '+str(y))
            xx=side*(12.7+S)
            sk=sketch(c,'x',xx,'M3 shank through sheet only');circle(sk,(xx,y,10),3)
            extrude(c,sk,-side*S,'M3 clearance shank')
            sk=sketch(c,'x',side*12.7,'Simplified M3 thread reference');circle(sk,(side*12.7,y,10),2.4)
            extrude(c,sk,-side*(8-S),'M3 thread minor-envelope reference')
            sk=sketch(c,'x',xx,'M3 screw head');circle(sk,(xx,y,10),5.5)
            extrude(c,sk,side*3,'M3 head');join_all(c);color(c,110,115,120)
            c.attributes.add('ME315','DirectMount','M3x8 passes through 1-16 sheet directly into bottom block. No sleeve, washer, shim or standoff between panel and block. Thread envelope simplified for CAD.')
    oc,slider=sheet('Sliding press plate - 1-16 aluminum','Slider','z',0,1,matrix(z=SLIDE))
    for x,y in A:countersink(slider,x,y,S,-1)
    color(slider,95,125,150)
    oc,base=sheet('Bottom mounting plate - 1-16 aluminum','Base','z',-S,1)
    for x in (-25,25):
        for y in (-25,25):countersink(base,x,y,0,-1)
    for x in (-9.5,9.5):
        for y in (-9.5,9.5):countersink(base,x,y,-S,1)
    base.attributes.add('ME315','OuterMounts','Four outer M3 countersunk holes replace the earlier M4 size so countersinks fit within 1-16 inch stock.')
    oc,hc=newpart('Original heater cartridge and leads')
    for i,b in enumerate(heaters):add_temp(hc,b,'Original heater '+str(i+1))
    log('Thin sheets, retained hexagons and narrow windows complete')
    for side in (-1,1):
        for end in (-1,1):
            for z in (24.6,104.2):
                x=side*CX;prefix=('L' if side<0 else 'R')+(' front' if end<0 else ' rear')+' '+str(z)
                oc,c=newpart(prefix+' corner washer - 1-16 aluminum')
                sk=sketch(c,'y',end*(Y-4.025),'12 mm washer');circle(sk,(x,end*(Y-4.025),z),11.4);circle(sk,(x,end*(Y-4.025),z),3.4)
                yextrude(c,sk,-end*S,annulus=True);sheets.append(c);color(c,180,185,190)
                oc,c=newpart(prefix+' M3 nut reference')
                yy=end*(Y-4.025-S);sk=sketch(c,'y',yy,'M3 nut reference')
                rr=5.5/math.sqrt(3)
                poly(sk,[(x+rr*math.cos(math.radians(a)),yy,z+rr*math.sin(math.radians(a))) for a in range(0,360,60)]);circle(sk,(x,yy,z),3.2)
                yextrude(c,sk,-end*2.4,annulus=True);color(c,115,120,125)
                oc,c=newpart(prefix+' M3x10 screw reference')
                yy=end*(Y+S);sk=sketch(c,'y',yy,'M3 screw shank');circle(sk,(x,yy,z),3);yextrude(c,sk,-end*10)
                sk=sketch(c,'y',yy,'M3 screw head');circle(sk,(x,yy,z),5.5);yextrude(c,sk,end*3);join_all(c);color(c,110,115,120)
    for mat,rgb in [('steel',(105,115,125)),('aluminum',(205,210,215))]:
        for old,cold in brass:
            oc,c=newpart(cold.name.replace('brass',mat),old.transform2);add_temp(c,mgr.copy(cold.bRepBodies.item(0)),mat+' specimen');color(c,*rgb);oc.isLightBulbOn=False
    uppernames=('Upper aluminum block','Upper brass specimen - nominal 8 mm','Load-cell mounting plate - 1-16 aluminum','Existing load cell - upper taps represented','Sliding press plate - 1-16 aluminum')
    rigid=adsk.core.ObjectCollection.create()
    for oc,c in parts:
        c.isOriginFolderLightBulbOn=False
        for sk in c.sketches:sk.isVisible=False
        for pl in c.constructionPlanes:pl.isLightBulbOn=False
        assert c.bRepBodies.count==(len(heaters) if c==hc else 1),(c.name,c.bRepBodies.count)
        assert all(b.isSolid and b.isValid for b in c.bRepBodies),c.name
        if c.name in uppernames:rigid.add(oc)
        elif oc.isLightBulbOn:oc.isGrounded=True
    root.rigidGroups.add(rigid,True).name='Upper compression stack'
    a=next(o for o,c in parts if c.name=='Sliding press plate - 1-16 aluminum');b=next(o for o,c in parts if c.name=='Right hexagonal side plate - 1-16 aluminum')
    geom=adsk.fusion.JointGeometry.createByPoint(a.bRepBodies.item(0).vertices.item(0));ji=root.asBuiltJoints.createInput(a,b,geom);ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
    j=root.asBuiltJoints.add(ji);j.name='Vertical guided compression';j.isLightBulbOn=False
    lim=j.jointMotion.slideLimits;lim.minimumValue=-.6;lim.maximumValue=.6;lim.isMinimumValueEnabled=True;lim.isMaximumValueEnabled=True
    doc.saveAs('ME315 Contact Rig V2 Rev D',folder,'CAD review: 1-16 sheets, broad webs, 5-16 seats and upper load-cell mount','')
    with open(os.path.join(OUT,'build_summary.json'),'w') as f:json.dump({'document':doc.name,'components':root.occurrences.count,'drawings_updated':False,'pin_fit':'Nominal 5-16 reference shank; final lathe fit unspecified','cell_top_depth_reference_mm':7,'top_taps_already_present':top_present,'sheet_mm':S,'minimum_web_mm':4,'no_standoffs':True,'side_mount_inner_x_mm':12.7,'sheet_components':[c.name for c in sheets]},f,indent=2)
    log('REV_D_GEOMETRY_COMPLETE')
try:build()
except:log(traceback.format_exc());print('REV_D_BUILD_FAILED')
