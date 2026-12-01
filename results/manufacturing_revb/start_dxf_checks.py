import adsk.core,adsk.fusion,os,json
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\manufacturing_revb'
app=adsk.core.Application.get()
# Use the initialized validation document from the previous pass. DXF geometry
# loads asynchronously; validation occurs in a separate console pass.
checkdoc.activate();adsk.doEvents()
de=adsk.fusion.Design.cast(checkdoc.products.itemByProductType('DesignProductType'));rt=de.rootComponent
with open(os.path.join(OUT,'checks','laser_manifest.json')) as h: mf=json.load(h)
pendingDXF=[]
for part in mf:
    op=app.importManager.createDXF2DImportOptions(os.path.join(OUT,'DXF_Inches',part['file']),rt.xYConstructionPlane)
    op.isSingleSketchResult=True
    assert app.importManager.importToTarget(op,rt)
    adsk.doEvents()
    sk=rt.sketches.item(rt.sketches.count-1)
    pendingDXF.append((part,sk))
app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
print('DXF_IMPORTS_QUEUED',len(pendingDXF),[(s.name,s.sketchCurves.count) for p,s in pendingDXF])
