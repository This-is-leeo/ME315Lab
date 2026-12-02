OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revb'
doc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
doc.activate(); adsk.doEvents()
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
root=design.rootComponent
assert not any('block guide pad' in o.component.name for o in root.occurrences), 'Guides already added'
S=3.175
for front in (True,False):
    side=-1 if front else 1
    y=side*16
    c=next(o.component for o in root.occurrences if o.component.name==('Front window frame - 1-8 aluminum' if front else 'Rear window frame - 1-8 aluminum'))
    sk=sketch(c,'y',y,'Upper block retaining crossbar')
    rect(sk,'y',y,(-18,53),(18,61))
    ip=c.features.extrudeFeatures.createInput(sk.profiles.item(0),F.JoinFeatureOperation)
    n=vec(0,0,1); n.transformBy(sk.transform)
    ip.setDistanceExtent(False,V.createByReal(side*S/n.y/10))
    f=c.features.extrudeFeatures.add(ip); f.name='Upper block guide retaining crossbar'; sk.isVisible=False
    for z in (12,57):
        for x in (-9.5,9.5): bore(c,'y',y,(x,y,z),3.4,-side*S,'M3 guide-pad mounting clearance')
    for lower in (True,False):
        z0=8 if lower else 53
        name=('Front' if front else 'Rear')+(' lower' if lower else ' upper')+' block guide pad - 1-8 aluminum'
        oc,pad=newpart(name)
        box(pad,-12.7,12.7,min(y,y-side*S),max(y,y-side*S),z0,z0+8,'Flat guide pad - 0.125 mm block clearance')
        for x in (-9.5,9.5):
            h=bore(pad,'y',y,(x,y,z0+4),2.5,side*S,'M3x0.5 guide-pad tap drill')
            fs=adsk.core.ObjectCollection.create()
            for face in h.sideFaces:
                if isinstance(face.geometry,adsk.core.Cylinder): fs.add(face)
            th=pad.features.threadFeatures
            ti=th.createThreadInfo(True,'ISO Metric profile','M3x0.5','6H')
            tii=th.createInput(fs,ti); tii.isModeled=False
            th.add(tii).name='M3x0.5 - 6H guide-pad thread'
        color(pad,177,187,198)
        oc.isGrounded=True; pad.isOriginFolderLightBulbOn=False
        for s in pad.sketches: s.isVisible=False
        for p in pad.constructionPlanes: p.isLightBulbOn=False
        pad.attributes.add('ME315','Fasteners','2 x M3x6 socket-head screws through frame into tapped guide pad; no bending')
    # Export a projected finished outline including the added bar and holes.
    face=next(f for f in c.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Plane) and abs(f.geometry.normal.y)>.99 and abs(f.pointOnFace.y*10-y)<1e-5)
    laser=c.sketches.add(face); laser.name='LASER CUT - finished frame with block guide'; laser.isVisible=False
    laser.saveAsDXF(os.path.join(OUT,('Front' if front else 'Rear')+'_window_frame.dxf'))

for o,pad in parts:
    face=next(f for f in pad.bRepBodies.item(0).faces if isinstance(f.geometry,adsk.core.Plane) and abs(f.geometry.normal.y)>.99)
    laser=pad.sketches.add(face); laser.name='LASER CUT - guide pad with 2.5 mm tap holes'; laser.isVisible=False
    laser.saveAsDXF(os.path.join(OUT,pad.name.replace(' - 1-8 aluminum','').replace(' ','_')+'.dxf'))
    for p in pad.constructionPlanes: p.isLightBulbOn=False
design.userParameters.add('front_rear_block_clearance',V.createByString('0.125 mm'),'mm','Each guide pad clears block face by 0.125 mm nominal')
doc.save('Added partial front/rear block retention and flat sheet guide pads')
print('BLOCK_GUIDES_COMPLETE')
