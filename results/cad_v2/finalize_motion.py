import adsk.core,adsk.fusion,os,json,traceback
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2'
app=adsk.core.Application.get()
doc=next(d for d in app.documents if d.name.startswith('ME315 Contact Rig V2'))
doc.activate(); design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType')); root=design.rootComponent
with open(os.path.join(OUT,'V2_final_checks.json')) as h: result=json.load(h)
try:
    a=next(o for o in root.occurrences if o.component.name=='Sliding press plate - 1-8 aluminum')
    b=next(o for o in root.occurrences if o.component.name=='Right pocketed guide - 1-8 aluminum')
    geom=adsk.fusion.JointGeometry.createByPoint(a.bRepBodies.item(0).vertices.item(0))
    ji=root.asBuiltJoints.createInput(a,b,geom)
    ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
    j=root.asBuiltJoints.add(ji); j.name='Vertical guided compression motion'
    limits=j.jointMotion.slideLimits
    limits.minimumValue=-.6; limits.isMinimumValueEnabled=True
    limits.maximumValue=.6; limits.isMaximumValueEnabled=True
    result.pop('joint_error',None)
    result['slider_joint']='Z axis, +/- 6 mm travel; downward travel assumes pin deformation, not modeled'
except: result['joint_error']=traceback.format_exc()
try:
    for o in root.occurrences:
        c=o.component
        if 'specimen' in c.name:
            rgb=(196,148,54) if 'brass' in c.name else ((195,205,215) if 'aluminum' in c.name else (90,100,115))
        elif 'guide' in c.name and 'shim' not in c.name: rgb=(108,139,160)
        elif 'plate' in c.name: rgb=(148,168,185)
        elif 'block' in c.name: rgb=(195,200,205)
        else: continue
        for b in c.bRepBodies:
            ap=design.appearances.addByCopy(b.appearance,c.name+' colored')
            # Current Fusion's physical appearance uses opaque_albedo.
            candidates=[ap.appearanceProperties.itemById(k) for k in ('opaque_albedo','generic_diffuse','metal_f0')]
            cp=next((p for p in candidates if p and isinstance(p,adsk.core.ColorProperty)),None)
            if cp: cp.value=adsk.core.Color.create(*rgb,255); b.appearance=ap
    result['appearance_properties']=[(p.id,p.objectType) for p in root.occurrences.item(0).component.bRepBodies.item(0).appearance.appearanceProperties]
except: result['appearance_error']=traceback.format_exc()

# Re-export exact current model and individual manufacturing parts.
ex=design.exportManager
result['step_success']=ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2.step'),root))
for name,filename in [('Lower heated aluminum block','Lower_heater_block.step'),('Upper aluminum block','Upper_block.step'),('Lower brass specimen - 8 mm','Specimen_pin_8mm.step')]:
    c=next(o.component for o in root.occurrences if o.component.name==name)
    ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,filename),c))
doc.save('Final V2: threaded holes, sliding joint, material colors and manufacturing exports')
ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2.f3d')))
cam=app.activeViewport.camera
cam.eye=adsk.core.Point3D.create(16,-24,16); cam.target=adsk.core.Point3D.create(0,0,5.5); cam.upVector=adsk.core.Vector3D.create(0,0,1)
cam.isFitView=True; app.activeViewport.camera=cam; app.activeViewport.fit(); app.activeViewport.refresh(); adsk.doEvents()
result['preview_saved']=app.activeViewport.saveAsImageFile(os.path.join(OUT,'ME315_Contact_Rig_V2.png'),1800,1400)
with open(os.path.join(OUT,'V2_final_checks.json'),'w') as h: json.dump(result,h,indent=2)
print('V2_FINALIZED',json.dumps({k:v for k,v in result.items() if k not in ('parts','appearance_properties')}))
