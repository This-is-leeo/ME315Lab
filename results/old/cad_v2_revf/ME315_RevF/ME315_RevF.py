"""Run inside Autodesk Fusion. Creates a new Rev F; never edits the Rev E source."""
import adsk.core, adsk.fusion, os, json, math, traceback

HERE=os.path.dirname(os.path.abspath(__file__))
S=1.5875
BLOCK_TOP=65.56
CELL_BOTTOM=BLOCK_TOP+S
CELL_TOP=CELL_BOTTOM+18
OUTLINE=[(-12.4,-15.2),(12.4,-15.2),(12.4,-10.4),(16.8,-10.4),
         (16.8,10.4),(12.4,10.4),(12.4,15.2),(-12.4,15.2),
         (-12.4,10.4),(-16.8,10.4),(-16.8,-10.4),(-12.4,-10.4)]

def run(context):
    app=adsk.core.Application.get();ui=app.userInterface
    out=os.path.join(HERE,'output');os.makedirs(out,exist_ok=True)
    try:
        with open(os.path.join(HERE,'configuration.json'),encoding='utf-8') as h:cfg=json.load(h)
        mode=cfg['locating_feature']
        if mode not in ('outer_body','central_neck'):
            answer,cancelled=ui.inputBox(
                'Choose which feature the top plate locates:\n\n'
                'BODY = 25 mm outer body, 25.3 mm opening. This leaves 2.55 mm front/rear webs; entering BODY accepts this local exception.\n\n'
                'NECK = 6 mm central neck, 6.3 mm opening. The top plate moves down to the neck.\n\n'
                'Enter BODY or NECK. Cancel makes no new design.',
                'Confirm load-cell locating feature','')
            if cancelled:return
            answer=answer.strip().upper()
            if answer not in ('BODY','NECK'):raise RuntimeError('Please enter BODY or NECK and run again.')
            mode='outer_body' if answer=='BODY' else 'central_neck'
            cfg['allow_2_55_mm_front_rear_web']=answer=='BODY'
        if mode=='outer_body' and not cfg.get('allow_2_55_mm_front_rear_web',False):
            raise RuntimeError('The 25.3 mm locating opening needs approval for its 2.55 mm front/rear webs.')
        hole=25.3 if mode=='outer_body' else 6.3
        plate_z=CELL_TOP-S if mode=='outer_body' else CELL_BOTTOM+6-S
        src=next((q for q in app.documents if q.name=='ME315 Contact Rig V2 Rev E'),None)
        imported=False
        if src is None:
            ip=app.importManager.createFusionArchiveImportOptions(os.path.join(HERE,'ME315_Contact_Rig_V2_RevE.f3d'))
            src=app.importManager.importToNewDocument(ip);imported=True
        if not src:raise RuntimeError('Could not open the bundled Rev E source.')
        sd=adsk.fusion.Design.cast(src.products.itemByProductType('DesignProductType'))
        if sd.rootComponent.occurrences.count!=37:raise RuntimeError('Expected the 37-component Rev E assembly.')
        mgr=adsk.fusion.TemporaryBRepManager.get();records=[]
        for o in sd.rootComponent.occurrences:
            records.append((o.component.name,o.transform2,[mgr.copy(b) for b in o.component.bRepBodies],
                            sum(b.volume for b in o.component.bRepBodies),o.isLightBulbOn))
        doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        d=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
        d.designType=adsk.fusion.DesignTypes.ParametricDesignType
        d.designIntent=adsk.fusion.DesignIntentTypes.HybridDesignIntentType
        root=d.rootComponent;root.name='ME315 Contact Rig V2 Rev F - loose load cell'
        V=adsk.core.ValueInput;F=adsk.fusion.FeatureOperations
        for n,value in [('sheet_thickness',S),('plate_body_width',24.8),('plate_length',30.4),
                        ('tab_span',33.6),('tab_length',20.8),('loadcell_locating_diameter',hole)]:
            d.userParameters.add(n,V.createByReal(value/10),'mm','Rev F nominal dimension')
        def p(x,y,z=0):return adsk.core.Point3D.create(x/10,y/10,z/10)
        def shift(z):
            m=adsk.core.Matrix3D.create();m.translation=adsk.core.Vector3D.create(0,0,z/10);return m
        def part(name,m):
            o=root.occurrences.addNewComponent(m);o.component.name=name;return o,o.component
        def copy_body(c,b,name):
            bf=c.features.baseFeatures.add();bf.name='Preserved Rev E geometry';bf.startEdit()
            q=c.bRepBodies.add(b,bf);bf.finishEdit();q.name=name;return q
        def finish(c,rgb):
            try:
                b=c.bRepBodies.item(0);a=d.appearances.addByCopy(b.appearance,c.name+' finish')
                for key in ('opaque_albedo','generic_diffuse','metal_f0'):
                    prop=a.appearanceProperties.itemById(key)
                    if isinstance(prop,adsk.core.ColorProperty):prop.value=adsk.core.Color.create(*rgb,255);break
                for b in c.bRepBodies:b.appearance=a
            except:pass
        def plate(c,opening=None):
            sk=c.sketches.add(c.xYConstructionPlane);sk.name='Rectangular plate and integral side tabs'
            ls=sk.sketchCurves.sketchLines
            for a,b in zip(OUTLINE,OUTLINE[1:]+OUTLINE[:1]):ls.addByTwoPoints(p(*a),p(*b))
            if opening:sk.sketchCurves.sketchCircles.addByCenterRadius(p(0,0),opening/20)
            profile=max(sk.profiles,key=lambda q:q.profileLoops.count)
            ip=c.features.extrudeFeatures.createInput(profile,F.NewBodyFeatureOperation)
            ip.setDistanceExtent(False,V.createByString('sheet_thickness'))
            c.features.extrudeFeatures.add(ip).name='1-16 inch aluminum';sk.isVisible=False
            c.attributes.add('ME315','Plate','Rectangle 24.8 x 30.4; two tabs 4.4 x 20.8; overall span 33.6 mm. No screw holes.')
            if opening:c.attributes.add('ME315','Locator','Diameter '+str(opening)+' mm; 0.30 mm diametral clearance. '+mode)
            finish(c,(135,160,180))
        changed=[];unchanged=[];parts={};cell_name=None
        for oldname,m,bodies,volume,visible in records:
            name=oldname
            if oldname=='Load-cell mounting plate - 1-16 aluminum':
                name='Lower rectangular support plate - 1-16 aluminum';m=shift(BLOCK_TOP)
                o,c=part(name,m);plate(c);changed.append(name)
            elif oldname=='Sliding press plate - 1-16 aluminum':
                name='Upper rectangular locating plate - 1-16 aluminum';m=shift(plate_z)
                o,c=part(name,m);plate(c,hole);changed.append(name)
            else:
                if oldname=='Existing load cell - upper taps represented':
                    name='Existing load cell - flipped and unbolted';cell_name=name
                    m=adsk.core.Matrix3D.create()
                    m.setToRotation(math.pi,adsk.core.Vector3D.create(1,0,0),p(0,0))
                    m.translation=adsk.core.Vector3D.create(0,0,CELL_TOP/10);changed.append(name)
                o,c=part(name,m)
                for i,b in enumerate(bodies):copy_body(c,b,name+' body '+str(i+1))
                assert abs(sum(b.volume for b in c.bRepBodies)-volume)<1e-9
                unchanged.append(oldname)
                finish(c,(196,148,54) if 'brass specimen' in name else (190,196,202) if 'block' in name or 'load cell' in name else (105,137,158))
            o.isLightBulbOn=visible;c.isOriginFolderLightBulbOn=False
            for sk in c.sketches:sk.isVisible=False
            assert c.bRepBodies.count==(3 if oldname=='Original heater cartridge and leads' else 1)
            assert all(b.isValid and b.isSolid for b in c.bRepBodies),name
            parts[name]=o
        # No rigid groups connect the load cell to either plate or block.
        # Keep the independent upper parts ungrounded for assembly review.
        free=('Upper aluminum block','Upper brass specimen - nominal 8 mm',
              'Upper steel specimen - nominal 8 mm','Upper aluminum specimen - nominal 8 mm',
              'Lower rectangular support plate - 1-16 aluminum',
              'Upper rectangular locating plate - 1-16 aluminum',cell_name)
        for name,o in parts.items():
            if name not in free and o.isLightBulbOn:o.isGrounded=True
        assert root.occurrences.count==37
        items=adsk.core.ObjectCollection.create()
        for o in root.occurrences:
            if o.isVisible:items.add(o)
        ii=d.createInterferenceInput(items);ii.areCoincidentFacesIncluded=False
        collisions=d.analyzeInterference(ii)
        report={'status':'built; export pending','revision':'F','locating_feature':mode,
                'locating_diameter_mm':hole,'plate_thickness_mm':S,'upper_plate_bottom_z_mm':plate_z,
                'circle_front_rear_web_mm':(30.4-hole)/2,'parts':37,
                'changed':changed,'preserved_body_geometry':unchanged,
                'load_cell_flipped':True,'load_cell_screws':0,'plate_screw_holes':0,
                'rigid_loadcell_attachments':0,'drawings_updated':False,
                'interferences':[{'one':i.entityOne.parentComponent.name,'two':i.entityTwo.parentComponent.name,
                                  'volume_mm3':i.interferenceBody.volume*1000} for i in collisions]}
        rp=os.path.join(out,'RevF_checks.json')
        with open(rp,'w') as h:json.dump(report,h,indent=2)
        if report['interferences']:raise RuntimeError('Interference found; see output/RevF_checks.json. No final CAD exported.')
        ex=d.exportManager
        assert ex.execute(ex.createSTEPExportOptions(os.path.join(out,'ME315_Contact_Rig_V2_RevF.step'),root))
        assert ex.execute(ex.createFusionArchiveExportOptions(os.path.join(out,'ME315_Contact_Rig_V2_RevF.f3d')))
        for name,eye in [('Isometric',(180,-260,170)),('Front',(0,-260,57))]:
            cam=app.activeViewport.camera;cam.eye=p(*eye);cam.target=p(0,0,57)
            cam.upVector=adsk.core.Vector3D.create(0,0,1);cam.isPerspective=False;cam.isFitView=True
            app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
            app.activeViewport.saveAsImageFile(os.path.join(out,'RevF_'+name+'.png'),1800,1500)
        report['status']='complete; native F3D and STEP exported'
        with open(rp,'w') as h:json.dump(report,h,indent=2)
        ui.messageBox('Rev F is built and checked.\n\nF3D, STEP, previews and checks:\n'+out+'\n\nThe Rev E source was not modified.','ME315 Rev F complete')
    except:
        msg=traceback.format_exc()
        with open(os.path.join(out,'BUILD_ERROR.txt'),'w') as h:h.write(msg)
        ui.messageBox('Rev F did not finish.\n\n'+msg,'ME315 Rev F build error')
