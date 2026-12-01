import adsk.core,adsk.fusion,os,json,math
OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_reve'
app=adsk.core.Application.get()
doc=next(q for q in app.documents if q.name=='ME315 Contact Rig V2 Rev E');doc.activate();adsk.doEvents()
d=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'));r=d.rootComponent
source=next(q for q in app.documents if q.name=='ME315 Contact Rig V2 Rev D')
sd=adsk.fusion.Design.cast(source.products.itemByProductType('DesignProductType'))
report={'document':doc.name,'components':r.occurrences.count,'hybrid':d.designIntent==adsk.fusion.DesignIntentTypes.HybridDesignIntentType,'parts':[],'blocks':[],'sheets':[],'direct_side_mounts':[]}
assert report['components']==37 and report['hybrid'] and r.bRepBodies.count==0
ex=d.exportManager
for o in r.occurrences:
    c=o.component;name=c.name
    assert not any(t in name.lower() for t in ('corner washer','standoff','sleeve','shim'))
    o.isLightBulbOn=not ('steel specimen' in name or 'aluminum specimen' in name)
    c.isBodiesFolderLightBulbOn=True;c.isOriginFolderLightBulbOn=False
    for b in c.bRepBodies:b.isLightBulbOn=True
    for sk in c.sketches:sk.isVisible=False
    assert all(b.isSolid and b.isValid for b in c.bRepBodies),name
    assert c.bRepBodies.count==(3 if name=='Original heater cartridge and leads' else 1)
    bb=c.bRepBodies.item(0).boundingBox;dims=[(getattr(bb.maxPoint,a)-getattr(bb.minPoint,a))*10 for a in ('x','y','z')]
    report['parts'].append({'name':name,'bodies':c.bRepBodies.count,'visible':o.isVisible})
    if '1-16 aluminum' in name or 'window frame' in name:
        assert abs(min(dims)-1.5875)<1e-5,(name,dims)
        report['sheets'].append({'name':name,'thickness_mm':min(dims)})
    if 'hexagonal side plate' in name:
        inner=bb.minPoint.x*10 if name.startswith('Right') else bb.maxPoint.x*10
        assert abs(abs(inner)-12.7)<1e-6
        report['direct_side_mounts'].append({'name':name,'inner_x_mm':inner,'gap_mm':0})
    if name in ('Upper aluminum block','Lower heated aluminum block'):
        old=next(q.component for q in sd.rootComponent.occurrences if q.component.name==name)
        vol=sum(b.volume*1000 for b in c.bRepBodies)
        assert abs(vol-sum(b.volume*1000 for b in old.bRepBodies))<1e-6
        cylinders=[]
        for f in c.bRepBodies.item(0).faces:
            g=f.geometry
            if isinstance(g,adsk.core.Cylinder):
                p=g.origin.copy();p.transformBy(o.transform2)
                cylinders.append({'diameter_mm':g.radius*20,'origin_local_mm':[v*10 for v in g.origin.asArray()],'origin_world_mm':[v*10 for v in p.asArray()],'axis':g.axis.asArray(),'bbox_mm':[[v*10 for v in f.boundingBox.minPoint.asArray()],[v*10 for v in f.boundingBox.maxPoint.asArray()]]})
        seats=[q for q in cylinders if abs(q['diameter_mm']-7.9375)<1e-6];assert len(seats)==1
        assert abs(seats[0]['bbox_mm'][1][2]-seats[0]['bbox_mm'][0][2]-6.5)<1e-5
        info={'name':name,'dimensions_mm':dims,'volume_mm3':vol,'unchanged_from_RevD':True,'cylinders':cylinders}
        report['blocks'].append(info)
        fn='Upper_Block.step' if name.startswith('Upper') else 'Lower_Block.step'
        assert ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,fn),c))
assert len(report['sheets'])==7 and len(report['direct_side_mounts'])==2
assert sum('M3x6 screw reference' in q['name'] for q in report['parts'])==8
assert sum('M3 nut reference' in q['name'] for q in report['parts'])==8
items=adsk.core.ObjectCollection.create()
for o in r.occurrences:
    if o.isVisible:items.add(o)
ii=d.createInterferenceInput(items);ii.areCoincidentFacesIncluded=False
result=d.analyzeInterference(ii)
report['interferences']=[{'one':q.entityOne.parentComponent.name,'two':q.entityTwo.parentComponent.name,'volume_mm3':q.interferenceBody.volume*1000} for q in result]
with open(os.path.join(OUT,'RevE_checks.json'),'w') as f:json.dump(report,f,indent=2)
assert not report['interferences'],report['interferences']
assert ex.execute(ex.createSTEPExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2_RevE.step'),r))
for name,eye in [('Isometric',(180,-260,170)),('Front',(0,-260,57))]:
    cam=app.activeViewport.camera;cam.eye=adsk.core.Point3D.create(*(v/10 for v in eye));cam.target=adsk.core.Point3D.create(0,0,5.7);cam.upVector=adsk.core.Vector3D.create(0,0,1);cam.isPerspective=False;cam.isFitView=True
    app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
    assert app.activeViewport.saveAsImageFile(os.path.join(OUT,'RevE_'+name+'.png'),1800,1500)
doc.save('Narrow M3 captures verified; aluminum blocks unchanged; block drawings issued separately')
assert ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'ME315_Contact_Rig_V2_RevE.f3d')))
print('REV_E_VERIFIED_AND_EXPORTED',json.dumps({'components':report['components'],'interferences':len(report['interferences']),'blocks_unchanged':True}))
