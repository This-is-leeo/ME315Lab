OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_reve'
with open(os.path.join(OUT,'profiles.json')) as h:cfg=json.load(h)
S=1.5875;Y=cfg['front_y'];SX=12.7;CX=SX+S/2
parts=[]
source=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev D')
sd=adsk.fusion.Design.cast(source.products.itemByProductType('DesignProductType'))
mgr=adsk.fusion.TemporaryBRepManager.get();records=[]
for o in sd.rootComponent.occurrences:
    if 'corner washer' in o.component.name:continue
    records.append({'name':o.component.name,'placement':o.transform2,'bodies':[mgr.copy(b) for b in o.component.bRepBodies],'vol':sum(b.volume*1000 for b in o.component.bRepBodies)})
assert len(records)==37,len(records)
doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
design.designType=adsk.fusion.DesignTypes.ParametricDesignType
design.designIntent=adsk.fusion.DesignIntentTypes.HybridDesignIntentType
root=design.rootComponent
design.userParameters.add('sheet_thickness',V.createByString('1.5875 mm'),'mm','1-16 inch aluminum')
design.userParameters.add('nut_pocket_height',V.createByString('5.7 mm'),'mm','Local 4 mm web exception authorized')
def mapped(off,u,v):return (off,u,v)
def side_sheet(c,side):
    x=side*SX;data=cfg['profiles']['Side'];sk=sketch(c,'x',x,'Original guide outline with narrow M3 nut captures')
    for obj in [data['outer']]+data['holes']:
        if obj['type']=='circle':circle(sk,(x,*obj['center']),obj['radius']*2)
        else:poly(sk,[(x,u,v) for u,v in obj['points']])
    pr=max(sk.profiles,key=lambda p:p.profileLoops.count)
    ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation);ip.setDistanceExtent(False,V.createByReal(side*S/10))
    c.features.extrudeFeatures.add(ip);sk.isVisible=False
    c.attributes.add('ME315','NutCapture','5.7 mm high x 2.6 mm deep pocket; 3.2 mm stem; no large washer; M3x6 screw. Local webs below 4 mm are intentional.')
def y_cylinder(c,x,y,z,d,dy):
    sk=sketch(c,'y',y,'M3 screw reference');circle(sk,(x,y,z),d)
    ip=c.features.extrudeFeatures.createInput(sk.profiles.item(0),F.NewBodyFeatureOperation)
    normal=vec(0,0,1);normal.transformBy(sk.transform);ip.setDistanceExtent(False,V.createByReal(dy/normal.y/10))
    c.features.extrudeFeatures.add(ip);sk.isVisible=False
for rec in records:
    name=rec['name'];placement=rec['placement']
    if name.endswith('M3 nut reference'):
        end=-1 if ' front ' in name else 1
        # Move the existing standard nut into the snug pocket, without a washer.
        t=placement.translation;t.y+=end*(14-(Y-4.025-S))/10;placement.translation=t
    if name.endswith('M3x10 screw reference'):name=name.replace('M3x10','M3x6')
    oc,c=newpart(name,placement)
    if 'hexagonal side plate' in name:
        side_sheet(c,-1 if name.startswith('Left') else 1);color(c,105,137,158)
    elif name.endswith('M3x6 screw reference'):
        side=-1 if name.startswith('L') else 1;end=-1 if ' front ' in name else 1;z=104.2 if '104.2' in name else 24.6
        xx=side*CX;yy=end*(Y+S)
        y_cylinder(c,xx,yy,z,3,-end*6);y_cylinder(c,xx,yy,z,5.5,end*3)
        tools=adsk.core.ObjectCollection.create();tools.add(c.bRepBodies.item(1))
        ci=c.features.combineFeatures.createInput(c.bRepBodies.item(0),tools);ci.operation=F.JoinFeatureOperation;c.features.combineFeatures.add(ci);color(c,110,115,120)
    else:
        for i,b in enumerate(rec['bodies']):add_temp(c,b,name+' geometry '+str(i+1))
        if 'brass specimen' in name:color(c,196,148,54)
        elif 'steel specimen' in name:color(c,105,115,125)
        elif 'aluminum specimen' in name or name.endswith('aluminum block'):color(c,195,200,205)
        elif 'load cell' in name:color(c,150,155,160)
        elif 'plate - 1-16' in name or 'window frame' in name:color(c,145,165,181)
        elif 'heater' in name:color(c,120,120,125)
        else:color(c,110,115,120)
        assert abs(sum(b.volume*1000 for b in c.bRepBodies)-rec['vol'])<1e-6,(name,'copied geometry changed')
    assert all(b.isValid and b.isSolid for b in c.bRepBodies),name
    assert c.bRepBodies.count==(3 if name=='Original heater cartridge and leads' else 1),(name,c.bRepBodies.count)
    oc.isLightBulbOn=not ('steel specimen' in name or 'aluminum specimen' in name)
    c.isOriginFolderLightBulbOn=False
    for sk in c.sketches:sk.isVisible=False
    for pl in c.constructionPlanes:pl.isLightBulbOn=False
uppernames=('Upper aluminum block','Upper brass specimen - nominal 8 mm','Load-cell mounting plate - 1-16 aluminum','Existing load cell - upper taps represented','Sliding press plate - 1-16 aluminum')
upper=adsk.core.ObjectCollection.create()
for oc,c in parts:
    if c.name in uppernames:upper.add(oc)
    elif oc.isLightBulbOn:oc.isGrounded=True
root.rigidGroups.add(upper,True).name='Upper compression stack'
a=next(o for o,c in parts if c.name=='Sliding press plate - 1-16 aluminum');b=next(o for o,c in parts if c.name=='Right hexagonal side plate - 1-16 aluminum')
geom=adsk.fusion.JointGeometry.createByPoint(a.bRepBodies.item(0).vertices.item(0));ji=root.asBuiltJoints.createInput(a,b,geom);ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
j=root.asBuiltJoints.add(ji);j.name='Vertical guided compression';j.isLightBulbOn=False
j.jointMotion.slideLimits.minimumValue=-.6;j.jointMotion.slideLimits.maximumValue=.6;j.jointMotion.slideLimits.isMinimumValueEnabled=True;j.jointMotion.slideLimits.isMaximumValueEnabled=True
doc.saveAs('ME315 Contact Rig V2 Rev E',source.dataFile.parentFolder,'Narrow M3 nut captures, no large corner washers; machined blocks unchanged','')
print('REV_E_GEOMETRY_COMPLETE',root.occurrences.count)
