import adsk.core, adsk.fusion, json, os, traceback
app=adsk.core.Application.get()
source_doc=app.activeDocument
base=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\ME315_DXF_Repair'
expected=json.load(open(os.path.join(base,'rewrite_validation.json')))
native_dir=os.path.join(base,'DXF_inches')
os.makedirs(native_dir,exist_ok=True)
report=[]
try:
    for item in expected:
        testdoc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        testdoc.name='DXF import validation - '+item['file']
        design=adsk.fusion.Design.cast(app.activeProduct)
        root=design.rootComponent
        path=os.path.join(base,'R12_inches',item['file'])
        options=app.importManager.createDXF2DImportOptions(path,root.xYConstructionPlane)
        options.isSingleSketchResult=True
        result=app.importManager.importToTarget2(options,root)
        sketches=list(root.sketches)
        assert len(sketches)==1,(item['file'],len(sketches))
        sketch=sketches[0]
        curves=list(sketch.sketchCurves)
        assert len(curves)==item['entities'],(item['file'],len(curves),item['entities'])
        bbox=sketch.boundingBox
        actual_mm=[(bbox.maxPoint.x-bbox.minPoint.x)*10,(bbox.maxPoint.y-bbox.minPoint.y)*10]
        expect_mm=[v*25.4 for v in item['size_inches']]
        assert all(abs(a-b)<.001 for a,b in zip(actual_mm,expect_mm)),(item['file'],actual_mm,expect_mm)
        assert sketch.profiles.count>0
        destination=os.path.join(native_dir,item['file'])
        assert sketch.saveAsDXF(destination)
        report.append({'file':item['file'],'imported':True,'curve_count':len(curves),'profiles':sketch.profiles.count,'size_mm':actual_mm,'expected_size_mm':expect_mm,'native_export':destination})
        if item['file'].startswith('Rev_F_upper'):
            camera=app.activeViewport.camera
            camera.viewOrientation=adsk.core.ViewOrientations.TopViewOrientation
            camera.isSmoothTransition=False
            app.activeViewport.camera=camera
            app.activeViewport.fit()
            app.activeViewport.saveAsImageFile(os.path.join(base,'Upper_Locator_Import_Check.png'),1200,900)
        testdoc.close(False)
        with open(os.path.join(base,'fusion_import_validation.json'),'w') as f:json.dump({'status':'running','files':report},f,indent=2)
    source_doc.activate()
    with open(os.path.join(base,'fusion_import_validation.json'),'w') as f:json.dump({'status':'success','files':report},f,indent=2)
    app.log('All seven corrected DXFs imported successfully at exact physical size.')
except:
    with open(os.path.join(base,'fusion_import_validation.json'),'w') as f:json.dump({'status':'failed','files':report,'error':traceback.format_exc()},f,indent=2)
    app.log(traceback.format_exc())
