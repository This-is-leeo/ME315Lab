OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revb'
doc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
doc.activate(); adsk.doEvents()
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
root=design.rootComponent
ex=design.exportManager
assert ex.execute(ex.createFusionArchiveExportOptions(os.path.join(OUT,'RevB_before_inward_frames.f3d')))
for j in list(root.asBuiltJoints):
    if j.name=='Vertical guided compression motion': j.deleteMe()
remove=[]
for o in root.occurrences:
    n=o.component.name
    if 'block guide pad' in n or 'patterned side plate' in n or 'window frame' in n: remove.append(o)
assert len(remove)==8,len(remove)
for o in reversed(remove):
    o.isGrounded=False
    assert o.deleteMe()

S=3.175; Y=12.825; HFRAME=106
def outline(sk,x):
    poly(sk,[(x,-Y,0),(x,Y,0),(x,Y,7),(x,Y+S,7),(x,Y+S,13),(x,Y,13),(x,Y,87),(x,Y+S,87),(x,Y+S,93),(x,Y,93),(x,Y,HFRAME),(x,-Y,HFRAME),(x,-Y,93),(x,-Y-S,93),(x,-Y-S,87),(x,-Y,87),(x,-Y,13),(x,-Y-S,13),(x,-Y-S,7),(x,-Y,7)])
def nutslot(sk,x,s,z):
    # M3 nut pocket sits above the lower block and above the moving slider.
    poly(sk,[(x,s*Y,z-1.6),(x,s*(Y-.5),z-1.6),(x,s*(Y-.5),z-2.85),(x,s*(Y-3.1),z-2.85),(x,s*(Y-3.1),z-1.6),(x,s*(Y-5),z-1.6),(x,s*(Y-5),z+1.6),(x,s*(Y-3.1),z+1.6),(x,s*(Y-3.1),z+2.85),(x,s*(Y-.5),z+2.85),(x,s*(Y-.5),z+1.6),(x,s*Y,z+1.6)])
for side in (-1,1):
    x=side*13
    oc,c=newpart(('Left' if side<0 else 'Right')+' patterned side plate - 1-8 aluminum')
    sk=sketch(c,'x',x,'Narrow frame side profile - 25.65 mm between guide faces')
    outline(sk,x)
    for y in (-8,8): circle(sk,(x,y,10),3.4)
    for s in (-1,1):
        for z in (22,100): nutslot(sk,x,s,z)
    pr=next(p for p in sk.profiles if p.profileLoops.count>=3)
    ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation)
    ip.setDistanceExtent(False,V.createByReal(side*S/10))
    f=c.features.extrudeFeatures.add(ip); f.name='Narrow flat aluminum side plate'; sk.isVisible=False
    cut=sketch(c,'x',x,'Small hexagonal viewing pattern and slider slot')
    rect(cut,'x',x,(-5.2,80),(5.2,99))
    for z in (30,45,60,73):
        for y in (-6,6): poly(cut,[(x,y,z-5),(x,y+3.5,z-2.5),(x,y+3.5,z+2.5),(x,y,z+5),(x,y-3.5,z+2.5),(x,y-3.5,z-2.5)])
    extrude(c,cut,side*S,'Smaller hexagonal windows',cut=True)
    color(c,108,139,160); oc.isGrounded=True

for front in (True,False):
    y=-Y if front else Y
    oc,c=newpart('Front window frame - 1-8 aluminum' if front else 'Rear window frame - 1-8 aluminum')
    sk=sketch(c,'y',y,'Inward frame - direct block guide, 0.125 mm clearance')
    if front: poly(sk,[(-20,y,0),(-4.5,y,0),(-4.5,y,8),(4.5,y,8),(4.5,y,0),(20,y,0),(20,y,HFRAME),(-20,y,HFRAME)])
    else: rect(sk,'y',y,(-20,0),(20,HFRAME))
    # Retain lower-block face coverage and the upper block's 8 mm guide bar.
    poly(sk,[(-11,y,17),(11,y,17),(11,y,26),(17,y,26),(17,y,53),(-17,y,53),(-17,y,26),(-11,y,26)])
    poly(sk,[(-17,y,61),(17,y,61),(17,y,82),(12.5,y,82),(12.5,y,93),(-12.5,y,93),(-12.5,y,82),(-17,y,82)])
    for x in (-14.5875,14.5875):
        for z in (22,100): circle(sk,(x,y,z),3.4)
        for z in (10,90): rect(sk,'y',y,(x-1.7,z-3.1),(x+1.7,z+3.1))
    pr=next(p for p in sk.profiles if p.profileLoops.count>=10)
    ip=c.features.extrudeFeatures.createInput(pr,F.NewBodyFeatureOperation)
    n=vec(0,0,1); n.transformBy(sk.transform)
    ip.setDistanceExtent(False,V.createByReal(((-S if front else S)/n.y)/10))
    f=c.features.extrudeFeatures.add(ip); f.name='Direct block guide and window frame'; sk.isVisible=False
    color(c,148,168,185); oc.isGrounded=True
    c.attributes.add('ME315','Fasteners','4 x M3x8 screws and captive M3 nuts in side plates; corner holes at z=22 and 100 mm')

for o,c in parts:
    c.isOriginFolderLightBulbOn=False
    for p in c.constructionPlanes: p.isLightBulbOn=False
    axis='x' if 'side plate' in c.name else 'y'
    face=max((f for f in c.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Plane) and abs(getattr(f.geometry.normal,axis))>.99),key=lambda f:f.area)
    laser=c.sketches.add(face); laser.name='LASER CUT - inward guide frame'; laser.isVisible=False
    fname=('Left_patterned_side_plate' if c.name.startswith('Left') else 'Right_patterned_side_plate' if c.name.startswith('Right') else 'Front_window_frame' if c.name.startswith('Front') else 'Rear_window_frame')
    laser.saveAsDXF(os.path.join(OUT,fname+'.dxf'))
a=next(o for o in root.occurrences if o.component.name=='Sliding press plate - 1-8 aluminum')
b=next(o for o in root.occurrences if o.component.name=='Right patterned side plate - 1-8 aluminum')
geom=adsk.fusion.JointGeometry.createByPoint(a.bRepBodies.item(0).vertices.item(0))
ji=root.asBuiltJoints.createInput(a,b,geom); ji.setAsSliderJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
j=root.asBuiltJoints.add(ji); j.name='Vertical guided compression motion'
lim=j.jointMotion.slideLimits; lim.minimumValue=-.6; lim.maximumValue=.6
lim.isMinimumValueEnabled=True; lim.isMaximumValueEnabled=True; j.isLightBulbOn=False
design.userParameters.itemByName('frame_height').expression='106 mm'
doc.save('Moved front/rear plates inward 3.175 mm; removed all four added guide pads')
print('INWARD_FRAMES_COMPLETE',root.occurrences.count)
