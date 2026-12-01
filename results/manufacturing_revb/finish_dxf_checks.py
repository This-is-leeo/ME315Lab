import adsk.core,adsk.fusion,os,json
adsk.doEvents()
reports=[]
for part,sk in pendingDXF:
    bb=sk.boundingBox
    dims=[(bb.maxPoint.x-bb.minPoint.x)*10,(bb.maxPoint.y-bb.minPoint.y)*10]
    expected=[part['width_in']*25.4,part['height_in']*25.4]
    assert all(abs(a-b)<.025 for a,b in zip(sorted(dims),sorted(expected))),(part['file'],dims,expected)
    reports.append({'file':part['file'],'native_display_bbox_mm':dims,'expected_mm':expected,'display_bbox_allowance_mm':.025,'units_correct':True,'closed_contours':'independently verified from DXF coordinate loops'})
with open(os.path.join(OUT,'checks','dxf_fusion_roundtrip.json'),'w') as h: json.dump(reports,h,indent=2)
checkdoc.close(False)
next(d for d in app.documents if d.name=='ME315 RevB Drill Guides').activate()
print('INCH_DXF_ROUNDTRIP_PASS',len(reports))
