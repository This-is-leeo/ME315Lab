OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revb'
os.makedirs(OUT,exist_ok=True)
notes=[]; parts=[]; dxf_sketches=[]

def side_outline(sk,x):
    # Flat tabs pass through matching slots in the front/back frame plates.
    poly(sk,[(x,-16,0),(x,16,0),(x,16,7),(x,19.175,7),(x,19.175,13),(x,16,13),(x,16,87),(x,19.175,87),(x,19.175,93),(x,16,93),(x,16,102),(x,-16,102),(x,-16,93),(x,-19.175,93),(x,-19.175,87),(x,-16,87),(x,-16,13),(x,-19.175,13),(x,-19.175,7),(x,-16,7)])

def tslot(sk,x,side,z):
    # Standard M3 nut: 5.5 mm AF, approximately 2.4 mm axial thickness.
    # Nut pocket lies outside the 25.4 mm block envelope.
    poly(sk,[(x,side*16,z-1.6),(x,side*15.5,z-1.6),(x,side*15.5,z-2.85),(x,side*12.9,z-2.85),(x,side*12.9,z-1.6),(x,side*11,z-1.6),(x,side*11,z+1.6),(x,side*12.9,z+1.6),(x,side*12.9,z+2.85),(x,side*15.5,z+2.85),(x,side*15.5,z+1.6),(x,side*16,z+1.6)])

def add_rigid_and_slider():
    upper=adsk.core.ObjectCollection.create()
    names=('Upper aluminum block','Upper brass specimen - 8 mm','Load-cell mounting plate - 1-8 aluminum','Existing load cell - original geometry','Sliding press plate - 1-8 aluminum')
    for o in root.occurrences:
        if o.component.name in names: upper.add(o)
        elif o.isLightBulbOn: o.isGrounded=True
    rg=root.rigidGroups.add(upper,True); rg.name='Upper compression stack'
    a=next(o for o in root.occurrences if o.component.name=='Sliding press plate - 1-8 aluminum')
    b=next(o for o in root.occurrences if o.component.name=='Right patterned side plate - 1-8 aluminum')
    geom=adsk.fusion.JointGeometry.createByPoint(a.bRepBodies.item(0).vertices.item(0))
    ji=root.asBuiltJoints.createInput(a,b,geom)
    ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
    j=root.asBuiltJoints.add(ji); j.name='Vertical guided compression motion'
    lim=j.jointMotion.slideLimits
    lim.minimumValue=-.6; lim.isMinimumValueEnabled=True
    lim.maximumValue=.6; lim.isMaximumValueEnabled=True
    j.isLightBulbOn=False

def build_revision():
    global root,design
    log('BEGIN REV B - steps 1 through 3 only; no drilling jigs')
    sdoc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2')
    src=adsk.fusion.Design.cast(sdoc.products.itemByProductType('DesignProductType'))
    folder=sdoc.dataFile.parentFolder
    mgr=adsk.fusion.TemporaryBRepManager.get()
    cellc=next(c for c in src.allComponents if c.name=='Existing load cell - original geometry')
    cellbody=mgr.copy(cellc.bRepBodies.item(0))
    holes=[]
    for f in cellc.bRepBodies.item(0).faces:
        g=f.geometry
        if isinstance(g,adsk.core.Cylinder) and abs(g.radius-.15)<1e-6 and abs(g.axis.z)>.99:
            v=(-g.origin.x*10,-g.origin.y*10)
            if v not in holes: holes.append(v)
    assert len(holes)==3,holes
    doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    design.designType=adsk.fusion.DesignTypes.ParametricDesignType
    design.designIntent=adsk.fusion.DesignIntentTypes.HybridDesignIntentType
    root=design.rootComponent
    H=17.78; E=15.; S=3.175
    entry=H+2*E; top=2*H+2*E; cellz=top+S; slidez=cellz+18
    ch=4.025/math.tan(math.radians(59)); tip=H-6.5-ch
    ps=-6.5-(ch-4/math.tan(math.radians(59)))
    parameters=[('block_width','25.4 mm'),('block_height','17.78 mm'),('pin_diameter','8 mm'),('pin_exposed','15 mm'),('pin_bore','8.05 mm'),('pin_straight_insertion','6.5 mm'),('drill_point','118 deg'),('tc_diameter','1.5 mm'),('tc_near','3 mm'),('tc_far','8 mm'),('sheet_thickness','3.175 mm'),('guide_clearance','0.3 mm'),('heater_diameter','6 mm'),('heater_length','20 mm'),('heater_bore','6.05 mm'),('heater_axis_height','4 mm'),('frame_height','102 mm')]
    for n,v in parameters: design.userParameters.add(n,V.createByString(v),'deg' if n=='drill_point' else 'mm','Rev B dimension')

    # Blocks retain V2 dimensions, seats, heater location and thread positions.
    for upper in (False,True):
        oc,c=newpart('Upper aluminum block' if upper else 'Lower heated aluminum block',matrix(z=top,flip=True) if upper else None)
        box(c,-12.7,12.7,-12.7,12.7,0,H,'1 x 1 x 0.7 inch block',expr='block_height')
        bore(c,'z',H,(0,0,H),8.05,-6.5,'Centered pin bore - diameter 8.05 mm')
        cone_z(c,H-6.5,tip,4.025,'118 degree blind drill point',cut=True)
        if not upper:
            bore(c,'y',12.7,(0,12.7,4),6.05,25.4,'Centered heater through-bore - diameter 6.05 mm')
            for side in (-1,1):
                for y in (-8,8): tap_side(c,side,y,10)
        else:
            for x in (-9.5,9.5):
                for y in (-9.5,9.5):
                    hf=bore(c,'z',0,(x,y,0),2.5,6,'M3x0.5 top plate tap drill')
                    fs=adsk.core.ObjectCollection.create()
                    for f in hf.sideFaces:
                        if isinstance(f.geometry,adsk.core.Cylinder): fs.add(f)
                    th=c.features.threadFeatures
                    tf=th.add(th.createInput(fs,th.createThreadInfo(True,'ISO Metric profile','M3x0.5','6H')))
                    tf.name='M3x0.5 - 6H tapped hole'
            for x,y in holes: bore(c,'z',0,(x,-y,0),5.8,3.2,'Load-cell bolt-head clearance')
        color(c,195,200,205)
    log('Blocks retained')

    for upper in (False,True):
        oc,c=newpart('Upper brass specimen - 8 mm' if upper else 'Lower brass specimen - 8 mm',matrix(z=entry,flip=True) if upper else matrix(z=H))
        sk=sketch(c,'y',0,'Turned pin profile - 15 mm exposure')
        poly(sk,[(0,0,-6.5-ch),(4,0,ps),(4,0,E),(0,0,E)])
        ax=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(pt(0,0,-12)),sk.modelToSketchSpace(pt(0,0,18))); ax.isConstruction=True
        rv=c.features.revolveFeatures; ip=rv.createInput(sk.profiles.item(0),ax,F.NewBodyFeatureOperation); ip.setAngleExtent(False,V.createByString('360 deg'))
        rv.add(ip); sk.isVisible=False
        for dist in (3,8): bore(c,'y',4 if upper else 0,(0,4 if upper else 0,E-dist),1.5,4,'TC 1.5 mm - '+str(dist)+' mm from contact')
        color(c,196,148,54)
    log('15 mm exposed pins; thermocouples at 3 and 8 mm')

    oc,mp=newpart('Load-cell mounting plate - 1-8 aluminum',matrix(z=top))
    box(mp,-12.7,12.7,-12.7,12.7,0,S,'Mounting plate blank',expr='sheet_thickness')
    for x,y in holes: bore(mp,'z',S,(x,y,S),3.4,-S,'M3 load-cell clearance - original 20 mm PCD')
    for x in (-9.5,9.5):
        for y in (-9.5,9.5):
            bore(mp,'z',S,(x,y,S),3.4,-S,'M3 top-block clearance')
            sk=sketch(mp,'y',y,'Flush M3 countersink section')
            poly(sk,[(x+1.7,y,S-1.1),(x+2.8,y,S),(x+1.7,y,S)])
            ax=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(pt(x,y,S-2)),sk.modelToSketchSpace(pt(x,y,S+1))); ax.isConstruction=True
            rv=mp.features.revolveFeatures; ip=rv.createInput(sk.profiles.item(0),ax,F.CutFeatureOperation); ip.setAngleExtent(False,V.createByString('360 deg')); rv.add(ip); sk.isVisible=False
    color(mp,148,168,185)
    dsk=sketch(mp,'z',0,'Laser mounting-plate outline and holes'); rect(dsk,'z',0,(-12.7,-12.7),(12.7,12.7))
    for x,y in holes: circle(dsk,(x,y,0),3.4)
    for x in (-9.5,9.5):
        for y in (-9.5,9.5): circle(dsk,(x,y,0),3.4)
    dsk.isVisible=False; dxf_sketches.append(('Load_cell_mounting_plate',dsk))
    oc,lc=newpart('Existing load cell - original geometry',matrix(z=cellz,turn=True)); add_temp(lc,cellbody,'Original 25 x 18 mm load cell')
    color(lc,150,155,160)

    # More solid main side plates: small hexagonal through-cutouts and a slide slot.
    side_stats=[]
    for side in (-1,1):
        x=side*13
        oc,c=newpart(('Left' if side<0 else 'Right')+' patterned side plate - 1-8 aluminum')
        sk=sketch(c,'x',x,'Laser side-plate profile with captive nut slots'); side_outline(sk,x)
        for y in (-8,8): circle(sk,(x,y,10),3.4)
        for sign in (-1,1):
            for z in (4.5,96.5): tslot(sk,x,sign,z)
        pr=next(p for p in sk.profiles if p.profileLoops.count>=3)
        ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation); ip.setDistanceExtent(False,V.createByReal(side*S/10))
        f=c.features.extrudeFeatures.add(ip); f.name='3.175 mm aluminum side plate'; sk.isVisible=False
        # All secondary patterns cut in a single feature; retained for editing.
        cut=sketch(c,'x',x,'Hexagonal viewing pattern and vertical slide slot')
        rect(cut,'x',x,(-5.2,80),(5.2,99))
        for z in (25,40,55,70):
            for y in (-6.5,6.5):
                poly(cut,[(x,y,z-6),(x,y+4.5,z-3),(x,y+4.5,z+3),(x,y,z+6),(x,y-4.5,z+3),(x,y-4.5,z-3)])
        extrude(c,cut,side*S,'Patterned side viewing cutouts',cut=True)
        # Single planar outline of the finished face for laser manufacturing.
        face=next(f for f in c.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Plane) and abs(f.geometry.normal.x)>.99 and abs(f.pointOnFace.x*10-x)<1e-5)
        laser=c.sketches.add(face); laser.name='LASER CUT - finished side plate'; laser.isVisible=False
        dxf_sketches.append((('Left' if side<0 else 'Right')+'_patterned_side_plate',laser))
        side_stats.append({'side':side,'face_area_mm2':face.area*100,'nominal_envelope_mm2':32*102})
        color(c,108,139,160)
    log('Sturdier patterned side plates complete')

    # Mostly open front and rear plates. All joints use flat tabs plus captive nuts.
    for front in (True,False):
        y=-16 if front else 16
        oc,c=newpart('Front window frame - 1-8 aluminum' if front else 'Rear window frame - 1-8 aluminum')
        sk=sketch(c,'y',y,'Laser front-back frame profile')
        if front:
            poly(sk,[(-20,y,0),(-4.5,y,0),(-4.5,y,8),(4.5,y,8),(4.5,y,0),(20,y,0),(20,y,102),(-20,y,102)])
        else: rect(sk,'y',y,(-20,0),(20,102))
        poly(sk,[(-12.5,y,17),(12.5,y,17),(12.5,y,20),(17,y,20),(17,y,82),(12.5,y,82),(12.5,y,93),(-12.5,y,93),(-12.5,y,82),(-17,y,82),(-17,y,20),(-12.5,y,20)])
        for x in (-14.5875,14.5875):
            for z in (4.5,96.5): circle(sk,(x,y,z),3.4)
            for z in (10,90): rect(sk,'y',y,(x-1.7,z-3.1),(x+1.7,z+3.1))
        pr=next(p for p in sk.profiles if p.profileLoops.count>=10)
        ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation)
        n=vec(0,0,1); n.transformBy(sk.transform)
        ip.setDistanceExtent(False,V.createByReal(((-S if front else S)/n.y)/10))
        f=c.features.extrudeFeatures.add(ip); f.name='Mostly open front-back frame'; sk.isVisible=False
        dxf_sketches.append(('Front_window_frame' if front else 'Rear_window_frame',sk)); color(c,148,168,185)
        c.attributes.add('ME315','Fasteners','4 x M3x8 socket screws into captive M3 nuts in side plates; slot-and-tab assembly, no bending')
    log('Open front and rear frame plates complete')

    for side in (-1,1):
        for y in (-8,8):
            oc,c=newpart(('L' if side<0 else 'R')+' guide spacing shim '+str(y)+' - 0.3 mm')
            sk=sketch(c,'x',side*12.7,'Shim annulus'); circle(sk,(side*12.7,y,10),6); circle(sk,(side*12.7,y,10),3.4)
            pr=next(p for p in sk.profiles if p.profileLoops.count==2)
            ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation); ip.setDistanceExtent(False,V.createByReal(side*.03)); c.features.extrudeFeatures.add(ip); sk.isVisible=False
    oc,c=newpart('Sliding press plate - 1-8 aluminum',matrix(z=slidez))
    sk=sketch(c,'z',0,'Laser sliding plate profile')
    poly(sk,[(-12.7,-12.7,0),(12.7,-12.7,0),(12.7,-5,0),(17.175,-5,0),(17.175,5,0),(12.7,5,0),(12.7,12.7,0),(-12.7,12.7,0),(-12.7,5,0),(-17.175,5,0),(-17.175,-5,0),(-12.7,-5,0)])
    extrude(c,sk,S,'Sliding plate with guide tabs',expr='sheet_thickness'); dxf_sketches.append(('Sliding_press_plate',sk)); color(c,95,125,150)

    oc,hc=newpart('Heater cartridge - 6 x 20 mm - 12V 40W')
    sk=sketch(hc,'y',10,'Heater metal section'); circle(sk,(0,10,4),6); extrude(hc,sk,20,'6 x 20 mm heater body')
    color(hc,120,120,125)
    # Leads belong to the purchased heater component, not to a machined part.
    for x in (-1.5,1.5):
        sk=sketch(hc,'y',-10,'Heater lead reference'); circle(sk,(x,-10,4),1.5); extrude(hc,sk,28,'Heater lead reference')
    brass=[(o,c) for o,c in parts if 'brass specimen' in c.name]
    for material,rgb in [('Steel',(100,110,120)),('Aluminum',(205,210,215))]:
        for old,cold in brass:
            oc,c=newpart(cold.name.replace('brass',material.lower()),old.transform2)
            add_temp(c,mgr.copy(cold.bRepBodies.item(0)),material+' specimen alternative'); color(c,*rgb); oc.isLightBulbOn=False
    for o,c in parts:
        c.isOriginFolderLightBulbOn=False; c.isBodiesFolderLightBulbOn=True
        for b in c.bRepBodies: b.isLightBulbOn=True
        for sk in c.sketches: sk.isVisible=False
        for pl in c.constructionPlanes: pl.isLightBulbOn=False
    add_rigid_and_slider()
    log('Hybrid components and sliding assembly complete')
    report={'name':'ME315 Contact Rig V2 Rev B','intent':design.designIntent,'hybrid':design.designIntent==adsk.fusion.DesignIntentTypes.HybridDesignIntentType,'pin_exposure_mm':E,'pin_overall_mm':E+6.5+ch,'contact_z_mm':H+E,'tc_distance_from_contact_mm':[3,8],'tc_spacing_mm':5,'frame_height_mm':102,'side_stats':side_stats,'parts':[],'notes':notes,'drill_jigs_created':False}
    for o,c in parts: report['parts'].append({'name':c.name,'visible':o.isVisible,'bodies':c.bRepBodies.count,'valid':all(b.isSolid and b.isValid for b in c.bRepBodies),'volume_mm3':sum(b.volume*1000 for b in c.bRepBodies)})
    entities=adsk.core.ObjectCollection.create()
    for o,c in parts:
        if o.isVisible: entities.add(o)
    ii=design.createInterferenceInput(entities); ii.areCoincidentFacesIncluded=False
    interference=design.analyzeInterference(ii)
    report['interferences']=[{'one':v.entityOne.parentComponent.name,'two':v.entityTwo.parentComponent.name,'volume_mm3':v.interferenceBody.volume*1000} for v in interference]
    doc.saveAs('ME315 Contact Rig V2 Rev B',folder,'Four-sided frame, 15 mm pins and separate Hybrid components','')
    ex=design.exportManager
    for name,sk in dxf_sketches: sk.saveAsDXF(os.path.join(OUT,name+'.dxf'))
    report['step_success']=ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2_RevB.step'),root))
    report['f3d_success']=ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2_RevB.f3d')))
    for name,out in [('Lower heated aluminum block','Lower_heater_block'),('Upper aluminum block','Upper_block'),('Lower brass specimen - 8 mm','Specimen_pin_8mm')]:
        c=next(c for o,c in parts if c.name==name); ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,out+'.step'),c))
    with open(os.path.join(OUT,'RevB_checks.json'),'w') as h: json.dump(report,h,indent=2)
    cam=app.activeViewport.camera; cam.eye=pt(180,-260,165); cam.target=pt(0,0,51); cam.upVector=vec(0,0,1); cam.isFitView=True
    app.activeViewport.camera=cam; app.activeViewport.fit(); app.activeViewport.refresh(); adsk.doEvents()
    app.activeViewport.saveAsImageFile(os.path.join(OUT,'ME315_Contact_Rig_V2_RevB.png'),1800,1400)
    log('REV_B_COMPLETE')

try: build_revision()
except: log(traceback.format_exc()); print('REV_B_FAILED - see build_log.txt')
