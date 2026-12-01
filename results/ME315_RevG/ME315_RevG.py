"""Fusion script: build an independent Rev G assembly and validate every solid.
Run through Utilities > Scripts and Add-Ins. Original files are never edited.
"""
import adsk.core, adsk.fusion, os, json, math, traceback, itertools

HERE=os.path.dirname(os.path.abspath(__file__))
V=adsk.core.ValueInput
F=adsk.fusion.FeatureOperations
handlers=[]
def run(context):
    app=adsk.core.Application.get()
    status={'status':'started','kernel_checks_completed':False}
    try:
        cfg=json.load(open(os.path.join(HERE,'profiles.json')))
        source_path=os.path.join(HERE,'Source_RevF','ME315_Contact_Rig_V2_RevF.f3d')
        source=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(source_path))
        if not source:raise RuntimeError('Could not import the original Rev F native assembly.')
        source_design=adsk.fusion.Design.cast(source.products.itemByProductType('DesignProductType'))
        mgr=adsk.fusion.TemporaryBRepManager.get()
        records=[]
        for old in source_design.rootComponent.allOccurrences:
            if old.component.occurrences.count:continue
            bodies=[]
            for b in old.component.bRepBodies:
                if not b.isVisible:continue
                tmp=mgr.copy(b)
                assert mgr.transform(tmp,old.transform2)
                bodies.append((tmp,b.name))
            if bodies:records.append({'name':old.component.name,'visible':old.isVisible,'bodies':bodies})
        doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        doc.name='ME315 Contact Rig V2 Rev G'
        design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
        design.designType=adsk.fusion.DesignTypes.ParametricDesignType
        try:design.designIntent=adsk.fusion.DesignIntentTypes.HybridDesignIntentType
        except:pass
        root=design.rootComponent
        for name,val,comment in [
            ('sheet_thickness',cfg['sheet_mm'],'1/16 inch aluminum sheet'),
            ('guide_y_inside',2*cfg['front_y'],'25.4 mm block plus 0.20 mm per face'),
            ('guide_x_inside',2*cfg['side_x'],'Direct mounting on existing 25.4 mm lower block; nominal contact fit in X'),
            ('plate_side_play',.2,'Total lateral play of each locating tab/slot pair'),
            ('opening_travel',cfg['travel_mm'],'Upward opening from specimen contact, not specimen penetration'),
            ('frame_height',cfg['height'],'Additional upper tabs retain 4.0 mm top edge ligament')]:
            design.userParameters.add(name,V.createByReal(val/10),'mm',comment)
        made=[]; sheetparts=[]; moving=[]
        def pt(x,y,z):return adsk.core.Point3D.create(x/10,y/10,z/10)
        def make(name):
            o=root.occurrences.addNewComponent(adsk.core.Matrix3D.create());o.component.name=name
            made.append(o);return o
        def skplane(c,axis,off,name):
            base={'x':c.yZConstructionPlane,'y':c.xZConstructionPlane,'z':c.xYConstructionPlane}[axis]
            if abs(off)>1e-10:
                ip=c.constructionPlanes.createInput()
                normal=getattr(base.geometry.normal,axis)
                ip.setByOffset(base,V.createByReal(off/normal/10))
                base=c.constructionPlanes.add(ip);base.isLightBulbOn=False
            sk=c.sketches.add(base);sk.name=name
            return sk
        def mappt(axis,off,p):
            u,v=p
            return pt(off,u,v) if axis=='x' else pt(u,off,v) if axis=='y' else pt(u,v,off)
        def shape(sk,axis,off,obj):
            if obj['type']=='circle':
                q=sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(mappt(axis,off,obj['center'])),obj['radius']/10)
                q.isFixed=True
            else:
                ps=obj['points']
                for a,b in zip(ps,ps[1:]+ps[:1]):
                    q=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(mappt(axis,off,a)),sk.modelToSketchSpace(mappt(axis,off,b)))
                    q.isFixed=True
        def ext(c,sk,axis,depth,operation,select=None):
            pr=select(sk.profiles) if select else max(sk.profiles,key=lambda p:p.profileLoops.count)
            ip=c.features.extrudeFeatures.createInput(pr,operation)
            n=adsk.core.Vector3D.create(0,0,1);n.transformBy(sk.transform)
            ip.setDistanceExtent(False,V.createByReal(depth/getattr(n,axis)/10))
            f=c.features.extrudeFeatures.add(ip);sk.isVisible=False
            return f
        S=cfg['sheet_mm'];Y=cfg['front_y'];SX=cfg['side_x']
        for rec in records:
            name=rec['name'];key=None;axis='z';off=0;depth=S
            if 'hexagonal side plate' in name:
                sign=-1 if name.startswith('Left') else 1
                key='Side';axis='x';off=sign*SX;depth=sign*S
                name=('Left' if sign<0 else 'Right')+' side plate - Rev G - two alignment tabs per edge'
            elif 'narrowed window frame' in name:
                front=name.startswith('Front');key='Front' if front else 'Rear'
                axis='y';off=-Y if front else Y;depth=-S if front else S
                name=key+' guide frame - Rev G - close block fit and captured plate guides'
            elif name.startswith('Rev F lower'):
                key='Lower';off=cfg['plate_z'][0];name='Lower rectangular support plate - Rev G - 0.2 mm lateral play'
            elif name.startswith('Rev F upper'):
                key='Upper';off=cfg['plate_z'][1];name='Upper rectangular locator plate - Rev G - 25.4 mm locator and cable relief'
            o=make(name);c=o.component
            if key:
                data=cfg['profiles'][key]
                sk=skplane(c,axis,off,'Rev G matched outline and slots')
                shape(sk,axis,off,data['outer'])
                for h in data['holes']:shape(sk,axis,off,h)
                feat=ext(c,sk,axis,depth,F.NewBodyFeatureOperation)
                feat.name='Rev G 1-16 inch sheet'
                if key=='Upper':
                    sk=skplane(c,'z',off,'Cable fitting clearance - 7 mm')
                    a=data['cable_relief']['half_width'];b=cfg['main_half_length']+.5;end=data['cable_relief']['end_y']
                    shape(sk,'z',off,{'type':'polygon','points':[[-a,-b],[a,-b],[a,end],[-a,end]]})
                    ext(c,sk,'z',S,F.CutFeatureOperation)
                sheetparts.append((o,key,axis,off))
                c.attributes.add('ME315','Revision','G')
            else:
                bf=c.features.baseFeatures.add();bf.name='Preserved Rev F solid geometry'
                bf.startEdit()
                for body,bname in rec['bodies']:
                    if (' M3 nut reference' in name or ' M3x6 screw reference' in name) and (' front ' in name or ' rear ' in name):
                        sign=-1 if ' front ' in name else 1
                        mt=adsk.core.Matrix3D.create();mt.translation=adsk.core.Vector3D.create(0,sign*(Y-15.5)/10,0)
                        assert mgr.transform(body,mt)
                    nb=c.bRepBodies.add(body,bf);nb.name=bname
                bf.finishEdit()
            o.isLightBulbOn=rec['visible']
            c.isOriginFolderLightBulbOn=False
            for sk in c.sketches:sk.isVisible=False
            for pl in c.constructionPlanes:pl.isLightBulbOn=False
            assert c.bRepBodies.count==(3 if name=='Original heater cartridge and leads' else 1),(name,c.bRepBodies.count)
            assert all(b.isValid and b.isSolid for b in c.bRepBodies),name
            if rec['visible'] and (name.startswith(('Upper aluminum block','Upper brass specimen','Load cell - inverted','Lower rectangular support','Upper rectangular locator'))):moving.append(o)
            elif rec['visible']:o.isGrounded=True
        assert len([o for o in made if o.isVisible])==33
        assert len(moving)==5,[o.name for o in moving]
        design.computeAll()
        health=[{'part':o.name,'feature':f.name,'message':f.errorOrWarningMessage} for o in made for f in o.component.features if f.healthState!=adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
        if health:raise RuntimeError('Unhealthy features: '+json.dumps(health))
        visible=[o for o in made if o.isVisible]
        solids=[(o,b) for o in visible for b in o.component.bRepBodies if b.isVisible]
        collisions=[];tested=0;positions=[0,.5,1,2,cfg['travel_mm']]
        for dz in positions:
            world=[]
            for o,b in solids:
                body=mgr.copy(b)
                if o in moving:
                    mt=adsk.core.Matrix3D.create();mt.translation=adsk.core.Vector3D.create(0,0,dz/10)
                    assert mgr.transform(body,mt)
                world.append((o.name,body))
            for (a,ba),(b,bb) in itertools.combinations(world,2):
                if a==b:continue
                tested+=1
                if not ba.boundingBox.intersects(bb.boundingBox):continue
                inter=mgr.copy(ba)
                if not mgr.booleanOperation(inter,bb,adsk.fusion.BooleanTypes.IntersectionBooleanType):
                    raise RuntimeError('Intersection operation failed: '+a+' / '+b)
                vol=inter.volume*1000
                if vol>.01:collisions.append({'a':a,'b':b,'opening_mm':dz,'overlap_mm3':vol})
        status.update({'kernel_checks_completed':True,'positions_mm':positions,'part_count':len(visible),'solid_count':len(solids),'pair_checks':tested,'interferences':collisions,'feature_warnings':health})
        if collisions:raise RuntimeError('Assembly interferences detected. See fusion_validation.json; exports stopped.')
        # Rigid grouping represents the seated test stack for guided opening checks.
        group=adsk.core.ObjectCollection.create()
        for o in moving:group.add(o)
        root.rigidGroups.add(group,True).name='Seated upper test stack - opening reference'
        support=next(o for o in moving if o.component.name.startswith('Lower rectangular'))
        guide=next(o for o in made if o.component.name.startswith('Right side plate'))
        geom=adsk.fusion.JointGeometry.createByPoint(support.bRepBodies.item(0).vertices.item(0))
        ji=root.asBuiltJoints.createInput(support,guide,geom)
        ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
        joint=root.asBuiltJoints.add(ji);joint.name='Guided opening - 0 to 4 mm'
        limits=joint.jointMotion.slideLimits;limits.minimumValue=0;limits.maximumValue=cfg['travel_mm']/10
        limits.isMinimumValueEnabled=True;limits.isMaximumValueEnabled=True
        joint.isLightBulbOn=False
        design.computeAll()
        app.activeViewport.fit()
        assert design.exportManager.execute(design.exportManager.createFusionArchiveExportOptions(os.path.join(HERE,'ME315_Contact_Rig_V2_RevG.f3d')))
        # A separate visible-only export avoids hidden alternative specimens in STEP.
        export_doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        ed=adsk.fusion.Design.cast(export_doc.products.itemByProductType('DesignProductType'));ed.designType=adsk.fusion.DesignTypes.DirectDesignType
        for old in visible:
            oc=ed.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create());oc.component.name=old.component.name
            for b in old.component.bRepBodies:oc.component.bRepBodies.add(mgr.copy(b))
        assert ed.exportManager.execute(ed.exportManager.createSTEPExportOptions(os.path.join(HERE,'ME315_Contact_Rig_V2_RevG.step')))
        export_doc.close(False);doc.activate()
        app.activeViewport.fit();app.activeViewport.refresh()
        app.activeViewport.saveAsImageFile(os.path.join(HERE,'RevG_Assembly.png'),1600,1200)
        status['status']='passed'
        app.userInterface.messageBox('Rev G built and checked. F3D, STEP, and the full validation report are beside this script.\n\nX cage width remains the nominal 25.4 mm direct mount. Confirm actual block width and deburr before a physical sliding-fit test.','ME315 Rev G')
    except:
        status['status']='failed';status['error']=traceback.format_exc()
        if app:app.log(status['error'])
    finally:
        with open(os.path.join(HERE,'fusion_validation.json'),'w') as f:json.dump(status,f,indent=2)

def stop(context):pass
