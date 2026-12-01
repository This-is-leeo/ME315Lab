OUT=r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\cad_v2_revb'
doc=next(d for d in app.documents if d.name=='ME315 Contact Rig V2 Rev B')
doc.activate(); adsk.doEvents()
design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
root=design.rootComponent
assert not any(o.component.name=='Bottom mounting plate - 1-8 aluminum' for o in root.occurrences), 'Base already added'
S=3.175
oc,c=newpart('Bottom mounting plate - 1-8 aluminum')
box(c,-32.7,32.7,-32.7,32.7,-S,0,'65.4 mm square base - 20 mm beyond block')
def countersink_y_axis(c,x,y,z,clear_d,head_d,up):
    # Rotate a triangular countersink section about the vertical screw axis.
    depth=(head_d-clear_d)/2
    sk=sketch(c,'y',y,'90 degree countersink section')
    poly(sk,[(x+clear_d/2,y,z+up*depth),(x+head_d/2,y,z),(x+clear_d/2,y,z)])
    ax=sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(pt(x,y,z-5)),sk.modelToSketchSpace(pt(x,y,z+5))); ax.isConstruction=True
    rv=c.features.revolveFeatures
    ip=rv.createInput(sk.profiles.item(0),ax,F.CutFeatureOperation); ip.setAngleExtent(False,V.createByString('360 deg'))
    f=rv.add(ip); f.name='90 degree countersink - head diameter '+str(head_d)+' mm'; sk.isVisible=False
for x in (-25,25):
    for y in (-25,25):
        bore(c,'z',0,(x,y,0),4.5,-S,'M4 outer mounting clearance')
        countersink_y_axis(c,x,y,0,4.5,8.4,-1)
lower=next(o.component for o in root.occurrences if o.component.name=='Lower heated aluminum block')
for x in (-9.5,9.5):
    for y in (-9.5,9.5):
        bore(c,'z',-S,(x,y,-S),3.4,S,'M3 bottom block mounting clearance')
        countersink_y_axis(c,x,y,-S,3.4,5.6,1)
        h=bore(lower,'z',0,(x,y,0),2.5,6,'M3x0.5 base mounting tap drill')
        fs=adsk.core.ObjectCollection.create()
        for f in h.sideFaces:
            if isinstance(f.geometry,adsk.core.Cylinder): fs.add(f)
        th=lower.features.threadFeatures
        ti=th.createThreadInfo(True,'ISO Metric profile','M3x0.5','6H')
        ip=th.createInput(fs,ti); ip.isModeled=False
        th.add(ip).name='M3x0.5 - 6H base mounting thread'
color(c,135,156,174); oc.isGrounded=True
c.isOriginFolderLightBulbOn=False
for p in c.constructionPlanes: p.isLightBulbOn=False
c.attributes.add('ME315','Fasteners','4 x M3x8 90-degree countersunk screws from underside to lower block; 4 outer M4 countersunk clearance holes on 50 mm square')
laser=sketch(c,'z',0,'LASER CUT - base through holes only; machine countersinks separately')
rect(laser,'z',0,(-32.7,-32.7),(32.7,32.7))
for x in (-25,25):
    for y in (-25,25): circle(laser,(x,y,0),4.5)
for x in (-9.5,9.5):
    for y in (-9.5,9.5): circle(laser,(x,y,0),3.4)
laser.isVisible=False; laser.saveAsDXF(os.path.join(OUT,'Bottom_mounting_plate.dxf'))
design.userParameters.add('base_width',V.createByString('65.4 mm'),'mm','20 mm extension on all four sides of 25.4 mm block')
design.userParameters.add('base_overhang',V.createByString('20 mm'),'mm','Beyond lower block in X and Y')
doc.save('Added 65.4 mm square countersunk base plate')
print('BASE_PLATE_COMPLETE')
