import adsk.core,adsk.fusion,os,json,traceback
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2'
app=adsk.core.Application.get()
doc=next(d for d in app.documents if d.name.startswith('ME315 Contact Rig V2'))
doc.activate(); adsk.doEvents()
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
root=design.rootComponent
result={}
for c in design.allComponents:
    if c.name not in ('Lower heated aluminum block','Upper aluminum block'): continue
    for h in c.features.extrudeFeatures:
        if 'tap drill' not in h.name: continue
        fs=adsk.core.ObjectCollection.create()
        for f in h.sideFaces:
            if isinstance(f.geometry,adsk.core.Cylinder) and abs(f.geometry.radius-.125)<.001: fs.add(f)
        if not fs.count: continue
        try:
            th=c.features.threadFeatures
            ti=th.createThreadInfo(True,'ISO Metric profile','M3x0.5','6H')
            ip=th.createInput(fs,ti); ip.isModeled=False
            tf=th.add(ip); tf.name='M3x0.5 - 6H tapped hole'
            result.setdefault('thread_features',[]).append(c.name+' / '+h.name)
        except Exception as e: result.setdefault('thread_errors',[]).append(str(e))

# Ground lower components; make the upper compression stack one rigid group.
try:
    upper=adsk.core.ObjectCollection.create()
    upnames=('Upper aluminum block','Upper brass specimen - 8 mm','Load-cell mounting plate - 1-8 aluminum','Existing load cell - original geometry','Sliding press plate - 1-8 aluminum')
    for o in root.occurrences:
        if o.component.name in upnames: upper.add(o)
        elif o.isLightBulbOn: o.isGrounded=True
    rg=root.rigidGroups.add(upper,True); rg.name='Upper compression stack'
    o1=next(o for o in root.occurrences if o.component.name=='Sliding press plate - 1-8 aluminum')
    o2=next(o for o in root.occurrences if o.component.name=='Right pocketed guide - 1-8 aluminum')
    ji=root.asBuiltJoints.createInput(o1,o2,None)
    ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
    j=root.asBuiltJoints.add(ji); j.name='Vertical guided compression motion'
    limits=j.jointMotion.slideLimits
    limits.minimumValue=-.6; limits.isMinimumValueEnabled=True
    limits.maximumValue=.6; limits.isMaximumValueEnabled=True
    result['slider_joint']='Z axis, +/- 6 mm nominal guide travel; pins require deformation for downward travel'
except Exception as e: result['joint_error']=traceback.format_exc()

# Correct initial part visibility in both the design and neutral export.
for o in root.occurrences:
    o.component.isBodiesFolderLightBulbOn=True
    for b in o.component.bRepBodies: b.isLightBulbOn=True
    o.isLightBulbOn=not ('steel specimen' in o.component.name or 'aluminum specimen' in o.component.name)
root.isBodiesFolderLightBulbOn=True
adsk.doEvents()
result['parts']=[{'name':o.component.name,'visible':o.isVisible,'bodies':o.component.bRepBodies.count} for o in root.occurrences]
try:
    coll=adsk.core.ObjectCollection.create()
    for o in root.occurrences:
        if o.isVisible: coll.add(o)
    ii=design.createInterferenceInput(coll)
    ii.areCoincidentFacesIncluded=False
    ints=design.analyzeInterference(ii)
    result['interferences']=[{'one':v.entityOne.parentComponent.name,'two':v.entityTwo.parentComponent.name,'volume_mm3':v.interferenceBody.volume*1000} for v in ints]
except Exception as e: result['interference_check_error']=str(e)

try:
    ex=design.exportManager
    step=ex.createSTEPExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2.step'),root)
    result['step_success']=ex.execute(step)
    result['step_bytes']=os.path.getsize(os.path.join(OUT,'ME315_Contact_Rig_V2.step'))
    result['f3d_success']=ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2.f3d')))
except Exception: result['export_error']=traceback.format_exc()
try:
    doc.save('Completed V2 geometry, M3 threads and vertical slider')
except Exception as e: result['save_error']=str(e)
cam=app.activeViewport.camera; cam.viewOrientation=adsk.core.ViewOrientations.IsoTopRightViewOrientation
cam.isFitView=True; app.activeViewport.camera=cam; app.activeViewport.fit(); app.activeViewport.refresh(); adsk.doEvents()
result['preview_saved']=app.activeViewport.saveAsImageFile(os.path.join(OUT,'ME315_Contact_Rig_V2.png'),1800,1400)
with open(os.path.join(OUT,'V2_final_checks.json'),'w') as h: json.dump(result,h,indent=2)
print('V2_FINISH',json.dumps(result))
