import adsk.core,adsk.fusion,os,json,math
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revd'
app=adsk.core.Application.get()
doc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev D')
doc.activate();adsk.doEvents()
d=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'));r=d.rootComponent
with open(os.path.join(OUT,'build_summary.json')) as h: summary=json.load(h)
report={'document':doc.name,'hybrid':d.designIntent==adsk.fusion.DesignIntentTypes.HybridDesignIntentType,'components':r.occurrences.count,'root_bodies':r.bRepBodies.count,'parts':[],'sheets':[],'pins':[],'blocks':[],'views':[],'drawings_updated':False,'dxf_updated':False}
assert report['hybrid'] and report['components']==45 and report['root_bodies']==0
for o in r.occurrences:
    c=o.component
    o.isLightBulbOn=not ('steel specimen' in c.name or 'aluminum specimen' in c.name)
    c.isBodiesFolderLightBulbOn=True;c.isOriginFolderLightBulbOn=False
    for b in c.bRepBodies:b.isLightBulbOn=True
    for s in c.sketches:s.isVisible=False
    for p in c.constructionPlanes:p.isLightBulbOn=False
    assert all(b.isValid and b.isSolid for b in c.bRepBodies),c.name
    assert c.bRepBodies.count==(3 if c.name=='Original heater cartridge and leads' else 1),(c.name,c.bRepBodies.count)
    report['parts'].append({'name':c.name,'visible':o.isVisible,'bodies':c.bRepBodies.count,'volume_mm3':sum(b.volume*1000 for b in c.bRepBodies)})
    bb=c.bRepBodies.item(0).boundingBox;dims=[(bb.maxPoint.x-bb.minPoint.x)*10,(bb.maxPoint.y-bb.minPoint.y)*10,(bb.maxPoint.z-bb.minPoint.z)*10]
    if c.name in summary['sheet_components']:
        assert abs(min(dims)-1.5875)<1e-5,(c.name,dims)
        report['sheets'].append({'name':c.name,'thickness_mm':min(dims),'dimensions_mm':dims})
    if 'specimen' in c.name:
        zs=sorted(set(round(f.geometry.origin.z*10,5) for f in c.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Cylinder) and abs(f.geometry.radius*20-1.5)<1e-5))
        assert zs==[7,12],(c.name,zs)
        assert abs(bb.maxPoint.z*10-15)<1e-5 and abs(bb.minPoint.z*10+6.5)<1e-5
        assert not any(isinstance(f.geometry,adsk.core.Cone) for f in c.bRepBodies.item(0).faces)
        report['pins'].append({'name':c.name,'exposure_mm':15,'tc_from_contact_mm':[3,8],'shank_diameter_reference_mm':7.9375,'fit_tolerance_specified':False,'flat_end':True})
    if c.name in ('Upper aluminum block','Lower heated aluminum block'):
        seat=next(f for f in c.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Cylinder) and abs(f.geometry.radius*20-7.9375)<1e-6)
        assert abs((seat.boundingBox.maxPoint.z-seat.boundingBox.minPoint.z)*10-6.5)<1e-5
        report['blocks'].append({'name':c.name,'seat_mm':7.9375,'seat_depth_mm':6.5,'flat_bottom':True})
assert not any(any(v in o.component.name.lower() for v in ('sleeve','standoff','spacing','shim')) for o in r.occurrences)
direct_mounts=[]
for o in r.occurrences:
    c=o.component
    if 'hexagonal side plate' not in c.name:continue
    bb=c.bRepBodies.item(0).boundingBox
    inner=bb.minPoint.x*10 if c.name.startswith('Right') else bb.maxPoint.x*10
    assert abs(abs(inner)-12.7)<1e-6,(c.name,inner)
    direct_mounts.append({'panel':c.name,'inner_x_mm':inner,'gap_to_bottom_block_mm':0,'spacer_present':False})
report['direct_side_mounts']=direct_mounts
assert len(direct_mounts)==2
cell=next(c for c in d.allComponents if c.name=='Existing load cell - upper taps represented')
top=[]
for f in cell.bRepBodies.item(0).faces:
    g=f.geometry
    if isinstance(g,adsk.core.Cylinder) and abs(g.radius*20-3)<1e-5 and abs(g.axis.z)>.99 and f.boundingBox.maxPoint.z>1.7999:
        v=[round(g.origin.x*10,5),round(g.origin.y*10,5)]
        if v not in top:top.append(v)
assert len(top)==3,top
report['upper_load_cell_M3_centers_mm']=top
items=adsk.core.ObjectCollection.create()
for o in r.occurrences:
    if o.isVisible:items.add(o)
ii=d.createInterferenceInput(items);ii.areCoincidentFacesIncluded=False
interference=d.analyzeInterference(ii)
report['interferences']=[{'one':i.entityOne.parentComponent.name,'two':i.entityTwo.parentComponent.name,'volume_mm3':i.interferenceBody.volume*1000} for i in interference]
with open(os.path.join(OUT,'RevD_checks.json'),'w') as h:json.dump(report,h,indent=2)
assert not report['interferences'],report['interferences']
ex=d.exportManager
report['step_success']=ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2_RevD.step'),r))
assert report['step_success']
for name,eye,up in [('Isometric',(180,-260,170),(0,0,1)),('Front',(0,-260,57),(0,0,1)),('Top',(0,0,260),(0,1,0))]:
    cam=app.activeViewport.camera
    cam.eye=adsk.core.Point3D.create(*(v/10 for v in eye))
    cam.target=adsk.core.Point3D.create(0,0,5.7)
    cam.upVector=adsk.core.Vector3D.create(*up);cam.isPerspective=False;cam.isFitView=True
    app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
    filename='RevD_'+name+'.png'
    assert app.activeViewport.saveAsImageFile(os.path.join(OUT,filename),1800,1500)
    report['views'].append(filename)
# Leave the front view on screen for the user's requested CAD verification.
cam=app.activeViewport.camera;cam.eye=adsk.core.Point3D.create(0,-26,5.7);cam.target=adsk.core.Point3D.create(0,0,5.7);cam.upVector=adsk.core.Vector3D.create(0,0,1);cam.isPerspective=False;cam.isFitView=True
app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
doc.save('Rev D CAD review complete; drawings await user verification')
report['fusion_success']=ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2_RevD.f3d')))
assert report['fusion_success']
with open(os.path.join(OUT,'RevD_checks.json'),'w') as h:json.dump(report,h,indent=2)
print('REV_D_REVIEW_READY',json.dumps({k:v for k,v in report.items() if k not in ('parts','pins','sheets','blocks')}))
