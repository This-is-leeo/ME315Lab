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
        ti=th.createThreadInfo(False,'ISO Metric profile','M3x0.5','6H')
        inp=th.createInput(faces,ti); inp.isModeled=False
        tf=th.add(inp); tf.name='M3x0.5 - 6H (tap after drilling)'
    except Exception as err:
        notes.append('M3 cosmetic thread failed; tap-drill geometry present: '+str(err))

def color(c,r,g,b):
    try:
        body=c.bRepBodies.item(0)
        a=design.appearances.addByCopy(body.appearance,c.name+' finish')
        prop=a.appearanceProperties.itemById('generic_diffuse')
        if prop: prop.value=adsk.core.Color.create(r,g,b,255)
        body.appearance=a
    except: pass

def add_temp(c,body,name):
    bf=c.features.baseFeatures.add(); bf.name=name
    bf.startEdit(); b=c.bRepBodies.add(body,bf); bf.finishEdit(); b.name=name
    return b

def do_build():
    global root,design
    log('BEGIN V2')
    source_document=next(d for d in app.documents if d.name=='first Version')
    src=adsk.fusion.Design.cast(source_document.products.itemByProductType('DesignProductType'))
    source_file=source_document.dataFile
    source_folder=source_file.parentFolder if source_file else next(p for p in app.data.dataProjects if p.name=='Me 315 Project').rootFolder
    # Reuse the supplied load cell body, including its original cable and holes.
    cellcomp=next(c for c in src.allComponents if c.name=='Loading Cell')
    mgr=adsk.fusion.TemporaryBRepManager.get()
    cellbody=mgr.copy(cellcomp.bRepBodies.item(0))
    # Verify source hole coordinates rather than guessing a commercial pattern.
    cell_holes=[]
    for f in cellcomp.bRepBodies.item(0).faces:
        g=f.geometry
        if isinstance(g,adsk.core.Cylinder) and abs(g.radius-.15)<1e-6 and abs(g.axis.z)>.99:
            pair=(-10*g.origin.x,-10*g.origin.y) # cable rotated to front -Y
            if pair not in cell_holes: cell_holes.append(pair)
    assert len(cell_holes)==3,cell_holes
    doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    design.designType=adsk.fusion.DesignTypes.ParametricDesignType
    root=design.rootComponent
    params=[('block_width','25.4 mm','Aluminum block width/depth'),('block_height','17.78 mm','Aluminum block height'),('pin_diameter','8 mm','Finished specimen diameter'),('pin_exposed','19.05 mm','Each pin exposure from block to contact'),('pin_bore','8.05 mm','Proposed removable fit; measure stock'),('pin_straight_insertion','6.5 mm','Full-diameter blind-hole depth'),('drill_point','118 deg','Included drill/pin-tip angle'),('tc_diameter','1.5 mm','Recovered from original CAD'),('tc_near','2.5 mm','Distance from contact face'),('tc_far','14 mm','Distance from contact face'),('sheet_thickness','3.175 mm','1/8 inch aluminum sheet'),('guide_clearance','0.3 mm','Each side at nominal temperature'),('heater_diameter','6 mm','Linked cartridge, overrides old simplified CAD'),('heater_length','20 mm','Linked cartridge length'),('heater_bore','6.05 mm','Proposed bore; finish to actual cartridge'),('heater_axis_height','4 mm','Above bottom of lower block')]
    for name,val,comment in params: design.userParameters.add(name,V.createByString(val),'deg' if name=='drill_point' else 'mm',comment)
    H=17.78; E=19.05; S=3.175; C=H+E; upper_entry=H+2*E; upper_top=2*H+2*E
    cone_h=4.025/math.tan(math.radians(59)); tip=H-6.5-cone_h
    pcone=4/math.tan(math.radians(59)); pin_shoulder=-6.5-(cone_h-pcone)
    log('Pin seat and heater clearance: '+str(tip-7.025)+' mm')

    # Lower and upper blocks. Upper is the same pin seat rotated to face down.
    for upper in (False,True):
        oc,c=newpart('Upper aluminum block' if upper else 'Lower heated aluminum block',matrix(z=upper_top,flip=True) if upper else None)
        box(c,-12.7,12.7,-12.7,12.7,0,H,'1 x 1 x 0.7 inch block',expr='block_height')
        bore(c,'z',H,(0,0,H),8.05,-6.5,'Centered pin bore - diameter 8.05 mm')
        cone_z(c,H-6.5,tip,4.025,'118 degree blind drill point',cut=True)
        if not upper:
            # XZ sketch normal -Y: positive extrusion travels towards front.
            bore(c,'y',12.7,(0,12.7,4),6.05,25.4,'Centered heater through-bore - diameter 6.05 mm')
            for side in (-1,1):
                for y in (-8,8): tap_side(c,side,y,10)
        else:
            # In local upper-block coordinates, z=0 is the top/outside face.
            for x in (-9.5,9.5):
                for y in (-9.5,9.5):
                    h=bore(c,'z',0,(x,y,0),2.5,6,'M3x0.5 top plate mounting tap drill')
                    try:
                        fs=adsk.core.ObjectCollection.create()
                        for f in h.sideFaces:
                            if isinstance(f.geometry,adsk.core.Cylinder): fs.add(f)
                        th=c.features.threadFeatures; ti=th.createThreadInfo(False,'ISO Metric profile','M3x0.5','6H')
                        th.add(th.createInput(fs,ti))
                    except Exception as err: notes.append('Upper M3 thread annotation: '+str(err))
            # Recesses clear the heads of bolts inserted upwards into the load cell.
            for x,y in cell_holes: bore(c,'z',0,(x,-y,0),5.8,3.2,'Load-cell bolt-head clearance pocket')
        color(c,180,190,200)
    log('Blocks complete')

    # Both pins: exact 8 mm diameter, flat contact faces, matched 118 degree tips.
    for upper in (False,True):
        oc,c=newpart('Upper brass specimen - 8 mm' if upper else 'Lower brass specimen - 8 mm',matrix(z=upper_entry,flip=True) if upper else matrix(z=H))
        sk=sketch(c,'y',0,'Specimen turned profile - 118 degree tip')
        poly(sk,[(0,0,-6.5-cone_h),(4,0,pin_shoulder),(4,0,E),(0,0,E)])
        ax=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(pt(0,0,-12)),sk.modelToSketchSpace(pt(0,0,22))); ax.isConstruction=True
        rv=c.features.revolveFeatures; ip=rv.createInput(sk.profiles.item(0),ax,F.NewBodyFeatureOperation); ip.setAngleExtent(False,V.createByString('360 deg'))
        f=rv.add(ip); f.name='Turn 8 mm pin with 118 degree end'; sk.isVisible=False
        # Holes enter the common front (-Y) side of the assembled pair.
        for dist in (2.5,14):
            local_y=4 if upper else 0
            # For upper rotation: local +Y is assembly front -Y.
            if upper: bore(c,'y',4,(0,4,E-dist),1.5,4,'TC diameter 1.5 - '+str(dist)+' mm from interface')
            else: bore(c,'y',0,(0,0,E-dist),1.5,4,'TC diameter 1.5 - '+str(dist)+' mm from interface')
        color(c,197,155,69)
        c.attributes.add('ME315','Material options','Steel, aluminum, brass; identical geometry, 2 pins per material')
    log('Specimens complete')

    # Load-cell mounting plate on upper block; no insulating layer.
    oc,mp=newpart('Load-cell mounting plate - 1-8 aluminum',matrix(z=upper_top))
    box(mp,-12.7,12.7,-12.7,12.7,0,S,'Mounting plate blank',expr='sheet_thickness')
    for x,y in cell_holes: bore(mp,'z',S,(x,y,S),3.4,-S,'Load-cell mounting clearance - M3 on original 20 mm PCD')
    for x in (-9.5,9.5):
        for y in (-9.5,9.5):
            bore(mp,'z',S,(x,y,S),3.4,-S,'Top block screw clearance - M3')
            # Machined 90 degree countersink, after laser cutting.
            sk=sketch(mp,'y',y,'M3 flush-head countersink section')
            poly(sk,[(x+1.7,y,S-1.1),(x+2.8,y,S),(x+1.7,y,S)])
            ax=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(pt(x,y,S-2)),sk.modelToSketchSpace(pt(x,y,S+1))); ax.isConstruction=True
            rv=mp.features.revolveFeatures; ip=rv.createInput(sk.profiles.item(0),ax,F.CutFeatureOperation); ip.setAngleExtent(False,V.createByString('360 deg')); rv.add(ip); sk.isVisible=False
    color(mp,160,173,186)

    # Original load cell retained exactly, rotated only to put cable at the front.
    cellz=upper_top+S
    oc,lc=newpart('Existing load cell - original geometry',matrix(z=cellz,turn=True))
    add_temp(lc,cellbody,'Original load cell - 25 mm x 18 mm')
    color(lc,135,142,150)

    # Left/right laser-cut guides, attached only to lower block.
    for side in (-1,1):
        x=side*13
        oc,g=newpart('Left pocketed guide - 1-8 aluminum' if side<0 else 'Right pocketed guide - 1-8 aluminum')
        sk=sketch(g,'x',x,'Laser cut guide profile')
        # Combined main viewing window plus upper narrow vertical slide slot.
        rect(sk,'x',x,(-16,0),(16,110))
        poly(sk,[(x,-13,18),(x,13,18),(x,13,88),(x,5.2,88),(x,5.2,107),(x,-5.2,107),(x,-5.2,88),(x,-13,88)])
        for y in (-8,8): circle(sk,(x,y,10),3.4)
        # Select outer material profile only, excluding the viewing window and holes.
        pr=next(p for p in sk.profiles if p.profileLoops.count>=4)
        ip=g.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation); ip.setDistanceExtent(False,V.createByReal(side*S/10))
        gf=g.features.extrudeFeatures.add(ip); gf.name='Laser-cut 3.175 mm guide'; sk.isVisible=False
        dxf_sketches.append((g.name,sk))
        color(g,120,150,170)
    log('Pocketed guides complete')

    for side in (-1,1):
        for y in (-8,8):
            oc,washer=newpart(('L' if side<0 else 'R')+' guide spacing shim '+str(y)+' - 0.3 mm')
            sk=sketch(washer,'x',side*12.7,'Shim annulus')
            circle(sk,(side*12.7,y,10),6)
            circle(sk,(side*12.7,y,10),3.4)
            pr=next(p for p in sk.profiles if p.profileLoops.count==2)
            ip=washer.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation)
            ip.setDistanceExtent(False,V.createByReal(side*.03))
            washer.features.extrudeFeatures.add(ip); sk.isVisible=False

    # Sliding third plate bears directly on load-cell top face; tabs ride in slots.
    slider_z=cellz+18
    oc,sp=newpart('Sliding press plate - 1-8 aluminum',matrix(z=slider_z))
    sk=sketch(sp,'z',0,'Laser cut sliding plate profile')
    poly(sk,[(-12.7,-12.7,0),(12.7,-12.7,0),(12.7,-5,0),(17.175,-5,0),(17.175,5,0),(12.7,5,0),(12.7,12.7,0),(-12.7,12.7,0),(-12.7,5,0),(-17.175,5,0),(-17.175,-5,0),(-12.7,-5,0)])
    extrude(sp,sk,S,'Sliding plate with integral guide tabs',expr='sheet_thickness')
    dxf_sketches.append((sp.name,sk)); color(sp,95,125,150)
    sp.attributes.add('ME315','Motion','Free vertical travel; press must act centrally over load-cell face. Guide tabs do not carry compression.')

    # Commercial heater to linked dimensions. Active metal centered below pin.
    oc,hc=newpart('Heater cartridge - 6 x 20 mm - 12V 40W')
    sk=sketch(hc,'y',10,'Heater metal section'); circle(sk,(0,10,4),6)
    extrude(hc,sk,20,'Heater active body - 20 mm'); color(hc,115,115,120)
    # Reference leads, kept as separate bodies for visibility.
    for x in (-1.5,1.5):
        sk=sketch(hc,'y',-10,'Heater lead reference'); circle(sk,(x,-10,4),1.5)
        extrude(hc,sk,28,'Heater wire reference')
        try:
            b=hc.bRepBodies.item(hc.bRepBodies.count-1)
            a=design.appearances.addByCopy(b.appearance,'Heater red lead '+str(x)); prop=a.appearanceProperties.itemById('generic_diffuse'); prop.value=adsk.core.Color.create(190,35,35,255); b.appearance=a
        except: pass
    log('Heater complete')

    # Add alternate steel and aluminum specimen pairs, hidden at assembly position.
    brass=[(o,c) for o,c in parts if 'brass specimen' in c.name]
    for mat,rgb in [('Steel',(100,110,120)),('Aluminum',(205,210,215))]:
        for oldoc,oldc in brass:
            oc,c=newpart(oldc.name.replace('brass',mat.lower()),oldoc.transform2)
            add_temp(c,mgr.copy(oldc.bRepBodies.item(0)),mat+' interchangeable specimen')
            color(c,*rgb); oc.isLightBulbOn=False

    # Hide construction items; each component retains its editable feature history.
    for o,c in parts:
        c.isOriginFolderLightBulbOn=False
        for sk in c.sketches: sk.isVisible=False
        for pl in c.constructionPlanes: pl.isLightBulbOn=False
    cam=app.activeViewport.camera
    cam.isFitView=True; cam.viewOrientation=adsk.core.ViewOrientations.IsoTopRightViewOrientation
    app.activeViewport.camera=cam; app.activeViewport.fit(); adsk.doEvents()

    # Verify geometry before export. Hidden alternatives are excluded from checks.
    report={'units':'mm','specimen_exposure':E,'pin_contact_z':C,'pin_total_length':E+6.5+cone_h,'pin_cylindrical_engagement':-pin_shoulder,'pin_tip_included_angle_deg':118,'tc_centers_from_interface':[2.5,14],'tc_diameter':1.5,'heater_axis_to_pin_axis':'intersect in plan at x=y=0','minimum_pin_tip_to_heater_bore_web':tip-7.025,'source_load_cell_hole_centers':cell_holes,'sheet_thickness':S,'guide_side_clearance':.3,'tab_side_clearance':.2,'vertical_tab_travel_down_before_window':slider_z-88,'parts':[],'notes':notes}
    for o,c in parts:
        record={'name':c.name,'visible':o.isLightBulbOn,'bodies':c.bRepBodies.count,'valid':True}
        for b in c.bRepBodies: record['valid']=record['valid'] and b.isSolid and b.isValid
        report['parts'].append(record)
    with open(os.path.join(OUT,'V2_geometry_checks.json'),'w') as h: json.dump(report,h,indent=2)
    try:
        doc.saveAs('ME315 Contact Rig V2',source_folder,'V2: open laser-cut guides, paired specimens, upper load cell','')
        log('Saved new V2 in original project')
    except Exception as err:
        notes.append('Cloud save unavailable: '+str(err)); log('Local export retained; cloud save: '+str(err))
    ex=design.exportManager
    ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2.f3d')))
    ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2.step')))
    for name,sk in dxf_sketches:
        sk.saveAsDXF(os.path.join(OUT,name.replace(' ','_').replace('/','-')+'.dxf'))
    # Mounting-plate laser profile: all clearance holes included, countersinks secondary.
    dsk=sketch(mp,'z',0,'Laser cut mounting plate outline and holes')
    rect(dsk,'z',0,(-12.7,-12.7),(12.7,12.7))
    for x,y in cell_holes: circle(dsk,(x,y,0),3.4)
    for x in (-9.5,9.5):
        for y in (-9.5,9.5): circle(dsk,(x,y,0),3.4)
    dsk.saveAsDXF(os.path.join(OUT,'Load_cell_mounting_plate.dxf')); dsk.isVisible=False
    ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2.f3d')))
    app.activeViewport.saveAsImageFile(os.path.join(OUT,'ME315_Contact_Rig_V2.png'),1800,1400)
    log('V2_BUILD_COMPLETE')

try:
    do_build()
except Exception:
    log(traceback.format_exc())
    print('V2_BUILD_FAILED - see build_log.txt')
