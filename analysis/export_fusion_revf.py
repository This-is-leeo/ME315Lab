import adsk.core, adsk.fusion, os, json, traceback
app=adsk.core.Application.get()
doc=app.activeDocument
design=adsk.fusion.Design.cast(app.activeProduct)
root=design.rootComponent
out=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\ME315_RevF'
try:
    assert 'Rev F' in doc.name
    visible=[o for o in root.allOccurrences if o.isVisible]
    manager=adsk.fusion.TemporaryBRepManager.get()
    stepdoc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    stepdesign=adsk.fusion.Design.cast(app.activeProduct)
    stepdesign.designType=adsk.fusion.DesignTypes.DirectDesignType
    stepdoc.name='ME315 Rev F visible assembly'
    exported=[]
    for o in visible:
        bodies=[b for b in o.component.bRepBodies if b.isVisible]
        if not bodies: continue
        newocc=stepdesign.rootComponent.occurrences.addNewComponent(o.transform2)
        newocc.component.name=o.component.name
        for body in bodies:
            newbody=newocc.component.bRepBodies.add(manager.copy(body))
            newbody.name=body.name
        exported.append(o.name)
    step_path=os.path.join(out,'ME315_Contact_Rig_V2_RevF.step')
    assert stepdesign.exportManager.execute(stepdesign.exportManager.createSTEPExportOptions(step_path))
    stepdoc.close(False)
    doc.activate()
    visibility={o.fullPathName:o.isLightBulbOn for o in root.occurrences}
    # Inspect and render the four updated load-path parts without the frame obstructing them.
    for o in root.occurrences:
        o.isLightBulbOn=any(o.component.name.startswith(p) for p in ['Upper aluminum block','Rev F lower','Rev F upper','Load cell - inverted'])
    camera=app.activeViewport.camera
    camera.isPerspective=False
    camera.eye=adsk.core.Point3D.create(12,-18,19)
    camera.target=adsk.core.Point3D.create(0,0,7)
    camera.upVector=adsk.core.Vector3D.create(0,0,1)
    camera.isSmoothTransition=False
    app.activeViewport.camera=camera
    app.activeViewport.fit()
    app.activeViewport.refresh()
    assert app.activeViewport.saveAsImageFile(os.path.join(out,'RevF_Load_Cell_Detail.png'),1600,1200)
    for o in root.occurrences: o.isLightBulbOn=visibility[o.fullPathName]
    app.activeViewport.fit()
    app.activeViewport.refresh()
    assert app.activeViewport.saveAsImageFile(os.path.join(out,'RevF_Assembly.png'),1600,1200)
    # Save again after restoring normal visibility and camera.
    doc.save('Rev F verified; native model, visible-assembly STEP, and inch DXFs exported.')
    native=os.path.join(out,'ME315_Contact_Rig_V2_RevF.f3d')
    assert design.exportManager.execute(design.exportManager.createFusionArchiveExportOptions(native))
    with open(os.path.join(out,'export_status.json'),'w') as f: json.dump({'status':'success','step_component_count':len(exported),'components':exported},f,indent=2)
    app.log('ME315 REV F EXPORTS COMPLETE')
except:
    with open(os.path.join(out,'export_error.txt'),'w') as f:f.write(traceback.format_exc())
    app.log(traceback.format_exc())
