import adsk.core,os
op=app.importManager.createDXF2DImportOptions(os.path.join(OUT,'checks','left_roundtrip_copy.dxf'),rt.xYConstructionPlane)
op.isSingleSketchResult=True
assert app.importManager.importToTarget(op,rt)
adsk.doEvents()
left_sk=rt.sketches.item(rt.sketches.count-1)
pendingDXF[0]=(mf[0],left_sk)
print('LEFT_REIMPORTED',left_sk.name,left_sk.sketchCurves.count)
