import adsk.core,adsk.fusion,os,json
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\manufacturing_revb'
app=adsk.core.Application.get()
doc=next(d for d in app.documents if d.name=='ME315 RevB Drill Guides')
doc.activate(); adsk.doEvents()
d=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'));r=d.rootComponent;ex=d.exportManager
report={'jig_exports':[],'dxf_imports':[]}
for o in r.occurrences:
    c=o.component;b=c.bRepBodies.item(0)
    op=ex.createSTLExportOptions(b,os.path.join(OUT,'Print_Guides',c.name+'.stl'))
    op.unitType=adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    op.meshRefinement=adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    op.sendToPrintUtility=False;op.isBinaryFormat=True
    assert ex.execute(op),c.name
    bb=b.boundingBox
    report['jig_exports'].append({'file':c.name+'.stl','valid_solid':b.isSolid and b.isValid,'volume_mm3':b.volume*1000,'dimensions_mm':[(bb.maxPoint.x-bb.minPoint.x)*10,(bb.maxPoint.y-bb.minPoint.y)*10,(bb.maxPoint.z-bb.minPoint.z)*10]})
assert ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'Print_Guides','ME315_RevB_Drill_Guides.f3d')))
assert ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,'Print_Guides','ME315_RevB_Drill_Guides.step'),r))
cam=app.activeViewport.camera;cam.viewOrientation=adsk.core.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True
app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
app.activeViewport.saveAsImageFile(os.path.join(OUT,'Print_Guides','Drill_Guides_Preview.png'),1800,1200)
source=next(doc for doc in app.documents if doc.name=='ME315 Contact Rig V2 Rev B')
sd=adsk.fusion.Design.cast(source.products.itemByProductType('DesignProductType'))
for name,file in [('Lower heated aluminum block','Lower_heater_block'),('Upper aluminum block','Upper_block'),('Lower brass specimen - 8 mm','Specimen_pin_8mm')]:
    c=next(c for c in sd.allComponents if c.name==name)
    assert sd.exportManager.execute(sd.exportManager.createSTEPExportOptions(os.path.join(OUT,'CAD',file+'.step'),c))
# Round-trip the actual inch DXFs through Fusion, verifying both unit metadata and contours.
vd=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
vd.activate(); adsk.doEvents()
v=adsk.fusion.Design.cast(vd.products.itemByProductType('DesignProductType'));vr=v.rootComponent
with open(os.path.join(OUT,'checks','laser_manifest.json')) as h: manifest=json.load(h)
for part in manifest:
    op=app.importManager.createDXF2DImportOptions(os.path.join(OUT,'DXF_Inches',part['file']),vr.xYConstructionPlane)
    op.isSingleSketchResult=True
    assert app.importManager.importToTarget(op,vr),part['file']
    sk=vr.sketches.item(vr.sketches.count-1);bb=sk.boundingBox
    dims=[(bb.maxPoint.x-bb.minPoint.x)*10,(bb.maxPoint.y-bb.minPoint.y)*10]
    expected=[part['width_in']*25.4,part['height_in']*25.4]
    assert all(abs(a-b)<.001 for a,b in zip(sorted(dims),sorted(expected))),(part['file'],dims,expected)
    assert sk.profiles.count>0,part['file']
    report['dxf_imports'].append({'file':part['file'],'native_bbox_mm':dims,'closed_profiles':sk.profiles.count,'units_correct':True})
vd.close(False)
doc.activate()
with open(os.path.join(OUT,'checks','cad_export_checks.json'),'w') as h: json.dump(report,h,indent=2)
print('MANUFACTURING_CAD_COMPLETE',len(report['jig_exports']),len(report['dxf_imports']))
