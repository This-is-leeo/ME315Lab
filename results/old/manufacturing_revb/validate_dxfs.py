import adsk.core,adsk.fusion,os,json
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\manufacturing_revb'
app=adsk.core.Application.get()
guide_doc=next(d for d in app.documents if d.name=='ME315 RevB Drill Guides')
checkdoc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
checkdoc.activate(); adsk.doEvents()
de=adsk.fusion.Design.cast(checkdoc.products.itemByProductType('DesignProductType'))
rt=de.rootComponent
with open(os.path.join(OUT,'checks','laser_manifest.json')) as h: manifest=json.load(h)
report=[]
for part in manifest:
    op=app.importManager.createDXF2DImportOptions(os.path.join(OUT,'DXF_Inches',part['file']),rt.xYConstructionPlane)
    op.isSingleSketchResult=True
    assert app.importManager.importToTarget(op,rt),part['file']
    sk=rt.sketches.item(rt.sketches.count-1);pts=[]
    # Sketch boundingBox has a display allowance. Use the actual line/circle geometry.
    for line in sk.sketchCurves.sketchLines:
        for p in (line.startSketchPoint.geometry,line.endSketchPoint.geometry): pts.append((p.x*10,p.y*10))
    for circle in sk.sketchCurves.sketchCircles:
        p=circle.centerSketchPoint.geometry; rr=circle.radius*10
        pts.extend([(p.x*10-rr,p.y*10-rr),(p.x*10+rr,p.y*10+rr)])
    if pts:
        dims=[max(p[a] for p in pts)-min(p[a] for p in pts) for a in range(2)]
        allowance=.0001
    else:
        # Fusion's referenced-DXF sketch may expose only an insertion point in this API.
        # Its display bounding box includes 0.01 mm padding on every edge.
        bb=sk.boundingBox
        dims=[(bb.maxPoint.x-bb.minPoint.x)*10,(bb.maxPoint.y-bb.minPoint.y)*10]
        allowance=.025
    expected=[part['width_in']*25.4,part['height_in']*25.4]
    assert all(abs(a-b)<allowance for a,b in zip(sorted(dims),sorted(expected))),(part['file'],dims,expected)
    report.append({'file':part['file'],'native_bbox_mm':dims,'expected_mm':expected,'bbox_allowance_mm':allowance,'units_correct':True,'closed_contours':'verified from DXF coordinates in make_inch_dxf.py'})
with open(os.path.join(OUT,'checks','dxf_fusion_roundtrip.json'),'w') as h: json.dump(report,h,indent=2)
checkdoc.close(False);guide_doc.activate()
print('INCH_DXF_ROUNDTRIP_PASS',len(report))
