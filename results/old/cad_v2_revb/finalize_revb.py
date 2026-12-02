import adsk.core,adsk.fusion,os,json,math,traceback
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revb'
app=adsk.core.Application.get()
doc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
doc.activate(); adsk.doEvents()
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
root=design.rootComponent
report={'name':doc.name,'hybrid':design.designIntent==adsk.fusion.DesignIntentTypes.HybridDesignIntentType,'drill_jigs_created':False,'parts':[],'specimens':[],'exports':{}}
for o in root.occurrences:
    c=o.component
    o.isLightBulbOn=not ('steel specimen' in c.name or 'aluminum specimen' in c.name)
    c.isBodiesFolderLightBulbOn=True; c.isOriginFolderLightBulbOn=False
    for b in c.bRepBodies: b.isLightBulbOn=True
    for sk in c.sketches: sk.isVisible=False
    for p in c.constructionPlanes: p.isLightBulbOn=False
    report['parts'].append({'name':c.name,'visible':o.isVisible,'bodies':c.bRepBodies.count,'valid':all(b.isSolid and b.isValid for b in c.bRepBodies),'volume_mm3':sum(b.volume*1000 for b in c.bRepBodies)})
    if 'specimen' in c.name:
        b=c.bRepBodies.item(0); bb=b.boundingBox
        zs=sorted(set(round(f.geometry.origin.z*10,6) for f in b.faces if isinstance(f.geometry,adsk.core.Cylinder) and abs(f.geometry.radius-.075)<1e-5 and abs(f.geometry.axis.y)>.99))
        assert len(zs)==2, (c.name,zs)
        assert all(abs(a-b)<1e-5 for a,b in zip(zs,[7,12])), zs
        assert abs(bb.maxPoint.z*10-15)<1e-5
        report['specimens'].append({'name':c.name,'exposed_mm':bb.maxPoint.z*10,'tc_local_z_mm':zs,'tc_from_contact_mm':[15-z for z in reversed(zs)]})
report['component_count']=root.occurrences.count
report['root_body_count']=root.bRepBodies.count
assert report['component_count']==21
assert not any('block guide pad' in p['name'] for p in report['parts'])
assert report['root_body_count']==0
assert all(p['valid'] for p in report['parts'])
assert all(p['bodies']==(3 if p['name'].startswith('Heater cartridge') else 1) for p in report['parts'])
slider=next(o.component for o in root.occurrences if o.component.name=='Sliding press plate - 1-8 aluminum')
assert abs(slider.bRepBodies.item(0).volume*1000-2332.5455)<1e-4
report['slider_body_count']=slider.bRepBodies.count
report['slider_volume_mm3']=slider.bRepBodies.item(0).volume*1000
report['guide_clearance_mm']=.125
report['upper_guide_bar_overlap_height_mm']=8
report['front_rear_plate_inward_movement_mm']=3.175
report['frame_height_mm']=106
report['frame_measurements']=[]
for o in root.occurrences:
    c=o.component
    if 'window frame' not in c.name and 'side plate' not in c.name: continue
    bb=c.bRepBodies.item(0).boundingBox
    y0=bb.minPoint.y*10; y1=bb.maxPoint.y*10
    report['frame_measurements'].append({'part':c.name,'min_y_mm':y0,'max_y_mm':y1,'retained_area_fraction':c.bRepBodies.item(0).volume*1000/3.175/(25.65*106) if 'side plate' in c.name else None})
    if c.name.startswith('Front'): assert abs(y1+12.825)<1e-5
    if c.name.startswith('Rear'): assert abs(y0-12.825)<1e-5
    assert abs(bb.maxPoint.z*10-106)<1e-5
report['base_footprint_mm']=[65.4,65.4]
report['base_overhang_from_block_mm']=20
report['base_outer_mounting']='4 x M4 clearance 4.5 mm, 90-degree countersink 8.4 mm, on 50 mm square'
report['base_block_mounting']='4 x M3 clearance 3.4 mm, underside 90-degree countersink 5.6 mm; tapped lower block'
entities=adsk.core.ObjectCollection.create()
for o in root.occurrences:
    if o.isVisible: entities.add(o)
ii=design.createInterferenceInput(entities); ii.areCoincidentFacesIncluded=False
ints=design.analyzeInterference(ii)
report['interferences']=[{'one':v.entityOne.parentComponent.name,'two':v.entityTwo.parentComponent.name,'volume_mm3':v.interferenceBody.volume*1000} for v in ints]
assert not report['interferences'],report['interferences']
ex=design.exportManager
for name,out in [(None,'ME315_Contact_Rig_V2_RevB'),('Lower heated aluminum block','Lower_heater_block'),('Upper aluminum block','Upper_block'),('Lower brass specimen - 8 mm','Specimen_pin_8mm')]:
    c=root if name is None else next(o.component for o in root.occurrences if o.component.name==name)
    path=os.path.join(OUT,out+'.step')
    report['exports'][out]=ex.execute(ex.createSTEPExportOptions(path,c))
    assert report['exports'][out], 'STEP export failed: '+out
doc.save('Final Rev B: direct inward front/rear guides, no extra pads, countersunk base')
report['exports']['fusion_archive']=ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2_RevB.f3d')))
cam=app.activeViewport.camera
cam.eye=adsk.core.Point3D.create(18,-26,16.5)
cam.target=adsk.core.Point3D.create(0,0,4.8)
cam.upVector=adsk.core.Vector3D.create(0,0,1)
cam.isFitView=True
app.activeViewport.camera=cam; app.activeViewport.fit(); app.activeViewport.refresh(); adsk.doEvents()
report['preview_saved']=app.activeViewport.saveAsImageFile(os.path.join(OUT,'ME315_Contact_Rig_V2_RevB.png'),1800,1400)
with open(os.path.join(OUT,'RevB_final_checks.json'),'w') as h: json.dump(report,h,indent=2)
print('REV_B_FINAL_CHECKS',json.dumps({k:v for k,v in report.items() if k not in ('parts','specimens')}))
